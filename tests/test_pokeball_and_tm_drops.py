from __future__ import annotations

import random
import unittest
from unittest.mock import patch

import database.db as db
import scripts.code.use_item as use_item
from database.models import InventoryItem
from scripts.code.pokeball_drop import (
    PokemonDrop,
    get_pokeball_rule,
    roll_chance,
    roll_drop_count,
    roll_pokeball_drops,
    roll_weighted,
    roll_xp,
)
from scripts.code.tm_drop import get_tm_element, roll_tm_skill_drop
from scripts.code.xp_progression import MAX_LEVEL
from tests.helpers import IsolatedDbTestCase


class TestPokeballDropRules(IsolatedDbTestCase):
    def test_random_helpers(self) -> None:
        self.assertFalse(roll_chance(0.0))
        self.assertFalse(roll_chance(-0.5))
        self.assertTrue(roll_chance(1.0))
        self.assertTrue(roll_chance(1.5))

        self.assertEqual(roll_weighted({"A": 1.0, "B": 0.0}), "A")
        self.assertEqual(roll_xp(10, 10), 10)
        self.assertEqual(roll_drop_count(1, 1.0), 1)
        self.assertEqual(roll_drop_count(4, 0.0), 1)
        self.assertEqual(roll_drop_count(4, 1.0), 4)

    def test_normal_and_elemental_balls_only_drop_stage_one(self) -> None:
        random.seed(42)
        for ball_name in (
            "Poke Ball",
            "Premier Ball",
            "Great Ball",
            "Ultra Ball",
            "Master Ball",
            "Dive Ball",
            "Dusk Ball",
            "Lure Ball",
            "Net Ball",
            "Sport Ball",
            "Moon Ball",
            "Beast Ball",
        ):
            rule = get_pokeball_rule(ball_name)
            self.assertTrue(rule.only_stage_one, ball_name)
            drops = roll_pokeball_drops(ball_name)
            self.assertGreaterEqual(len(drops), 1, ball_name)
            self.assertLessEqual(len(drops), rule.max_pokemon, ball_name)
            for d in drops:
                self.assertEqual(d.pokemon.stage, 1, f"{ball_name} dropped {d.pokemon.name}")
                self.assertGreaterEqual(d.gained_xp, rule.min_xp)
                self.assertLessEqual(d.gained_xp, rule.max_xp)
                if rule.allowed_elements:
                    elems = {e.strip() for e in d.pokemon.element.split(",")}
                    self.assertTrue(
                        elems.intersection(rule.allowed_elements),
                        f"{ball_name} dropped {d.pokemon.name} ({d.pokemon.element})",
                    )

    def test_repeat_ball_only_drops_owned_and_excludes_max_level(self) -> None:
        # Empty collection -> Repeat Ball returns no drops
        self.assertEqual(roll_pokeball_drops("Repeat Ball"), [])

        # Evolved owned Pokémon CAN drop from Repeat Ball
        db.add_owned_pokemon("Pikachu")
        db.add_owned_pokemon("Bulbasaur")
        bulba = db.get_owned_pokemon_by_name("Bulbasaur")
        assert bulba is not None
        db.update_owned_pokemon_progress(bulba.pokemon_id, level=MAX_LEVEL, xp=0)

        for _ in range(10):
            drops = roll_pokeball_drops("Repeat Ball")
            self.assertTrue(drops)
            for d in drops:
                self.assertEqual(d.pokemon.name, "Pikachu")


class TestOpenPokeballsAndTmUse(IsolatedDbTestCase):
    def test_open_all_pokeballs_stacks_repeats_keeps_new_first_and_handles_lucky_egg(self) -> None:
        db.add_owned_pokemon("Rattata")
        db.add_owned_pokemon("Eevee")
        eevee = db.get_owned_pokemon_by_name("Eevee")
        assert eevee is not None
        db.update_owned_pokemon_buffs(eevee.pokemon_id, "Lucky Egg:2")

        p_new = db.get_pokemon_by_name("Bulbasaur")
        p_old = db.get_pokemon_by_name("Rattata")
        p_egg = db.get_pokemon_by_name("Eevee")
        assert p_new is not None and p_old is not None and p_egg is not None

        db.add_inventory_item("Poke Ball", 6, "pokeballs", "pokeballs/Poke Ball.png")
        ball = db.get_inventory_item("Poke Ball")
        assert ball is not None

        # 5 rolls yield drops; 6th returns [] so 1 ball remains unspent
        drops_seq = [
            [PokemonDrop(p_old, 12)],
            [PokemonDrop(p_new, 15)],
            [PokemonDrop(p_new, 15)],
            [
                PokemonDrop(p_old, 12)
            ],  # Total for Rattata = 24 XP (120% of Lv.1's 20 XP -> Lv.2 + 4 XP)
            [PokemonDrop(p_egg, 10)],  # Eevee with Lucky Egg -> 15 XP (+50% XP ×1.5)
            [],
        ]

        with patch.object(
            use_item,
            "roll_pokeball_drops",
            side_effect=lambda _name: drops_seq.pop(0) if drops_seq else [],
        ):
            opened, entries = use_item._open_pokeballs(ball, max_open_count=6)

        self.assertEqual(opened, 5)
        remaining_ball = db.get_inventory_item("Poke Ball")
        assert remaining_ball is not None
        self.assertEqual(remaining_ball.quantity, 1)

        # New Pokémon is placed first, stays NEW with 0 XP and Lv.1 despite dropping twice
        self.assertEqual([e.pokemon.name for e in entries], ["Bulbasaur", "Rattata", "Eevee"])
        self.assertTrue(entries[0].is_new)
        self.assertEqual(entries[0].gained_xp, 0)
        bulba_owned = db.get_owned_pokemon_by_name("Bulbasaur")
        assert bulba_owned is not None
        self.assertEqual((bulba_owned.level, bulba_owned.xp), (1, 0))

        # Rattata stacked 12 + 12 = 24 XP -> 120% badge, leveled up to Lv.2 with 4 XP leftover
        self.assertFalse(entries[1].is_new)
        self.assertEqual(entries[1].gained_xp, 24)
        self.assertEqual(entries[1].xp_percent, 120)
        self.assertEqual(entries[1].new_level, 2)
        rattata_owned = db.get_owned_pokemon_by_name("Rattata")
        assert rattata_owned is not None
        self.assertEqual((rattata_owned.level, rattata_owned.xp), (2, 4))

        # Eevee got Lucky Egg ×1.5 (15 XP persisted) and consumed 1 charge (2 -> 1)
        self.assertEqual(entries[2].badge_text, "+50% XP ×1.5")
        eevee_owned = db.get_owned_pokemon_by_name("Eevee")
        assert eevee_owned is not None
        self.assertEqual(eevee_owned.xp, 15)
        self.assertIn("Lucky Egg:1", eevee_owned.buffs)

    def test_tm_drop_and_use_tm_unlock_and_choice_specs(self) -> None:
        self.assertEqual(get_tm_element("TM Fire"), "Fire")
        self.assertEqual(get_tm_element("Unknown"), "Normal")
        self.assertIsNone(roll_tm_skill_drop("TM Fire"))

        db.add_owned_pokemon("Charmander")
        charmander = db.get_owned_pokemon_by_name("Charmander")
        assert charmander is not None
        # Raise level to 70 so skill can level up freely
        db.update_owned_pokemon_progress(charmander.pokemon_id, level=70, xp=0)
        db.update_owned_pokemon_buffs(charmander.pokemon_id, "Choice Specs:3")
        db.add_inventory_item("TM Fire", 2, "tms", "tms/TM Fire.png")

        tm_item = InventoryItem(1, "TM Fire", 2, "tms", "tms/TM Fire.png")
        rng = random.Random(7)
        drop = roll_tm_skill_drop("TM Fire", rng=rng)
        assert drop is not None
        self.assertEqual(drop.pokemon.name, "Charmander")
        self.assertNotEqual(drop.ability_name.lower(), "hit")

        # First TM unlocks the skill (NEW)
        with patch.object(use_item, "roll_tm_skill_drop", return_value=drop):
            first_entries = use_item._use_tm(tm_item)
        self.assertEqual(len(first_entries), 1)
        self.assertTrue(first_entries[0].is_new)
        self.assertEqual(first_entries[0].badge_text, "NEW")

        # Second TM grants XP ×1.5 via Choice Specs and decrements charges (3 -> 2)
        charmander_refreshed = db.get_owned_pokemon_by_name("Charmander")
        assert charmander_refreshed is not None
        drop.owned_pokemon = charmander_refreshed
        drop.gained_xp = 10
        with patch.object(use_item, "roll_tm_skill_drop", return_value=drop):
            second_entries = use_item._use_tm(tm_item)
        self.assertEqual(len(second_entries), 1)
        self.assertFalse(second_entries[0].is_new)
        self.assertEqual(second_entries[0].badge_text, "+10 XP ×1.5")

        abilities = {
            a.ability_name: a for a in db.get_owned_pokemon_abilities(charmander_refreshed.id)
        }
        self.assertEqual(abilities[drop.ability_name].xp, 15)

        charmander_after = db.get_owned_pokemon_by_name("Charmander")
        assert charmander_after is not None
        self.assertIn("Choice Specs:2", charmander_after.buffs)
        self.assertIsNone(db.get_inventory_item("TM Fire"))


if __name__ == "__main__":
    unittest.main()
