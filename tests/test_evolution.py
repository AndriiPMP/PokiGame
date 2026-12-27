from __future__ import annotations

import json
import unittest

import database.db as db
from database.models import InventoryItem
from scripts.code.evolution import (
    EVOLUTIONS_FILE,
    apply_evolution_stone,
    get_evolution_candidates,
    required_friendship_for_evolution,
)
from tests.helpers import IsolatedDbTestCase


class TestEvolutionChainsAndStones(IsolatedDbTestCase):
    def test_evolution_json_references_valid_catalog_pokemon(self) -> None:
        chains: dict[str, list[str]] = json.loads(EVOLUTIONS_FILE.read_text(encoding="utf-8"))
        self.assertGreater(len(chains), 400)

        catalog = {p.name: p for p in db.get_all_pokemon()}
        for source, targets in chains.items():
            self.assertIn(source, catalog, f"Missing source: {source}")
            self.assertTrue(targets, f"Empty targets for {source}")
            for target in targets:
                self.assertIn(target, catalog, f"Missing target: {target}")
                self.assertEqual(
                    catalog[target].stage,
                    catalog[source].stage + 1,
                    f"Unexpected stage step: {source} -> {target}",
                )

    def test_required_friendship_thresholds(self) -> None:
        self.assertEqual(required_friendship_for_evolution(1), 10)
        self.assertEqual(required_friendship_for_evolution(2), 20)

    def test_linear_evolution_respects_friendship_and_canonical_chain(self) -> None:
        db.add_owned_pokemon("Pichu")
        db.set_active_pokemon("Pichu")
        pichu = db.get_owned_pokemon_by_name("Pichu")
        assert pichu is not None

        # Friendship 9 is not enough for stage 1 -> 2
        db.update_owned_pokemon_friendship(pichu.pokemon_id, 9, 0)
        self.assertEqual(get_evolution_candidates("Thunder Stone"), [])

        # Friendship 10 unlocks Pichu -> Pikachu (NOT Piloswine!)
        db.update_owned_pokemon_friendship(pichu.pokemon_id, 10, 0)
        candidates = get_evolution_candidates("Thunder Stone")
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0].current_pokemon.name, "Pichu")
        self.assertEqual(candidates[0].target_pokemon.name, "Pikachu")

        db.add_inventory_item("Thunder Stone", 1, "stones", "stones/Thunder Stone.png")
        stone = InventoryItem(1, "Thunder Stone", 1, "stones", "stones/Thunder Stone.png")
        res = apply_evolution_stone(stone, candidates[0])
        self.assertTrue(res.success)
        self.assertTrue(db.has_pokemon("Pikachu"))
        self.assertFalse(db.has_pokemon("Pichu"))
        self.assertEqual(db.get_player().active_pokemon, "Pikachu")
        self.assertIsNone(db.get_inventory_item("Thunder Stone"))

        # Stage 2 -> 3 needs friendship 20
        pikachu = db.get_owned_pokemon_by_name("Pikachu")
        assert pikachu is not None
        self.assertEqual(get_evolution_candidates("Thunder Stone"), [])
        db.update_owned_pokemon_friendship(pikachu.pokemon_id, 20, 0)
        next_candidates = get_evolution_candidates("Thunder Stone")
        self.assertEqual(len(next_candidates), 1)
        self.assertEqual(next_candidates[0].target_pokemon.name, "Raichu")

    def test_branched_eevee_evolution_matches_stone_element(self) -> None:
        db.add_owned_pokemon("Eevee")
        eevee = db.get_owned_pokemon_by_name("Eevee")
        assert eevee is not None
        db.update_owned_pokemon_friendship(eevee.pokemon_id, 10, 0)

        fire_cands = get_evolution_candidates("Fire Stone")
        water_cands = get_evolution_candidates("Water Stone")
        thunder_cands = get_evolution_candidates("Thunder Stone")

        self.assertEqual([c.target_pokemon.name for c in fire_cands], ["Flareon"])
        self.assertEqual([c.target_pokemon.name for c in water_cands], ["Vaporeon"])
        self.assertEqual([c.target_pokemon.name for c in thunder_cands], ["Jolteon"])

    def test_apply_evolution_stone_rejects_duplicate_target_without_consuming_stone(self) -> None:
        db.add_owned_pokemon("Pichu")
        db.add_owned_pokemon("Pikachu")
        pichu = db.get_owned_pokemon_by_name("Pichu")
        assert pichu is not None
        db.update_owned_pokemon_friendship(pichu.pokemon_id, 10, 0)
        db.add_inventory_item("Thunder Stone", 1, "stones", "stones/Thunder Stone.png")

        candidates = get_evolution_candidates("Thunder Stone")
        self.assertEqual(len(candidates), 1)
        stone = InventoryItem(1, "Thunder Stone", 1, "stones", "stones/Thunder Stone.png")
        res = apply_evolution_stone(stone, candidates[0])
        self.assertFalse(res.success)
        self.assertIn("уже имеется", res.message)
        # Stone was NOT consumed
        inv = db.get_inventory_item("Thunder Stone")
        assert inv is not None
        self.assertEqual(inv.quantity, 1)


if __name__ == "__main__":
    unittest.main()
