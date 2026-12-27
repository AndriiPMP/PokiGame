from __future__ import annotations

import unittest

import database.db as db
from scripts.code.pokemon_sorting import (
    SORT_BY_ATTACK,
    SORT_BY_HP,
    SORT_BY_LEVEL,
    SORT_BY_RARITY,
    sort_owned_by_attack,
    sort_owned_by_hp,
    sort_owned_by_level,
    sort_owned_by_rarity,
    sort_owned_pokemon,
)
from tests.helpers import IsolatedDbTestCase


class TestPokemonSorting(IsolatedDbTestCase):
    def setUp(self) -> None:
        super().setUp()
        # Add 3 Pokémon of different rarities: Common, Starter, Legendary
        db.add_owned_pokemon("Rattata")
        db.add_owned_pokemon("Bulbasaur")
        db.add_owned_pokemon("Mewtwo")

        rattata = db.get_owned_pokemon_by_name("Rattata")
        bulba = db.get_owned_pokemon_by_name("Bulbasaur")
        mewtwo = db.get_owned_pokemon_by_name("Mewtwo")
        assert rattata is not None and bulba is not None and mewtwo is not None

        # Make Rattata highest level (10), Bulbasaur mid (5) with attack buffs, Mewtwo Lv.1
        db.update_owned_pokemon_progress(rattata.pokemon_id, level=10, xp=5)
        db.update_owned_pokemon_progress(bulba.pokemon_id, level=5, xp=0)
        db.update_owned_pokemon_buffs(bulba.pokemon_id, "+Attack, +X-Attack, Life Orb")

        db.set_active_pokemon("Rattata")

    def test_active_pokemon_is_always_first_across_all_modes(self) -> None:
        owned = db.get_owned_pokemon()
        for mode in (SORT_BY_ATTACK, SORT_BY_HP, SORT_BY_RARITY, SORT_BY_LEVEL):
            sorted_list = sort_owned_pokemon(owned, sort_mode=mode)
            self.assertEqual(sorted_list[0].name, "Rattata", f"Failed for mode={mode}")

    def test_sort_by_rarity_order(self) -> None:
        owned = db.get_owned_pokemon()
        result = sort_owned_by_rarity(owned, active_pokemon_name="NoneActive")
        self.assertEqual([p.name for p in result], ["Mewtwo", "Bulbasaur", "Rattata"])

    def test_sort_by_level_order(self) -> None:
        owned = db.get_owned_pokemon()
        result = sort_owned_by_level(owned, active_pokemon_name="NoneActive")
        self.assertEqual([p.name for p in result], ["Rattata", "Bulbasaur", "Mewtwo"])

    def test_sort_by_hp_order(self) -> None:
        owned = db.get_owned_pokemon()
        result = sort_owned_by_hp(owned, active_pokemon_name="NoneActive")
        hps = [p.max_hp for p in result]
        self.assertEqual(hps, sorted(hps, reverse=True))

    def test_sort_by_attack_accounts_for_buffs(self) -> None:
        owned = db.get_owned_pokemon()
        # Bulbasaur has +Attack, +X-Attack, Life Orb -> higher attack than Lv.10 Rattata
        result = sort_owned_by_attack(owned, active_pokemon_name="NoneActive")
        self.assertEqual(result[0].name, "Bulbasaur")


if __name__ == "__main__":
    unittest.main()
