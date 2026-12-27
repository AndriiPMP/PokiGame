from __future__ import annotations

import unittest
from unittest.mock import patch

import database.db as db
import scripts.code.fight as fight
from scripts.code.fight import (
    FIGHT_POWER_MULTIPLIER,
    attack_pokemon,
    calculate_fight_hp_loss,
    has_negative_buff,
    roll_fight_rewards,
)
from tests.helpers import IsolatedDbTestCase


class TestFightHelpers(unittest.TestCase):
    def test_has_negative_buff(self) -> None:
        self.assertFalse(has_negative_buff(""))
        self.assertFalse(has_negative_buff("+Attack, Amulet Coin:500"))
        self.assertTrue(has_negative_buff("+Attack, -Poison"))
        self.assertTrue(has_negative_buff("-Burn"))

    def test_calculate_fight_hp_loss_curve(self) -> None:
        # Equal power -> leaves 1 HP (damage = max_hp - 1)
        self.assertEqual(calculate_fight_hp_loss(20, 20, 20), 19)
        self.assertEqual(calculate_fight_hp_loss(20, 20, 25), 19)
        # Slightly stronger (21 vs 20) -> 18 damage (leaves 2 HP)
        self.assertEqual(calculate_fight_hp_loss(20, 21, 20), 18)
        # 4x stronger (ratio <= 0.25) -> 0 damage
        self.assertEqual(calculate_fight_hp_loss(20, 80, 20), 0)
        self.assertEqual(calculate_fight_hp_loss(20, 100, 10), 0)
        # Zero/invalid attack or power -> 0 damage
        self.assertEqual(calculate_fight_hp_loss(20, 0, 20), 0)
        self.assertEqual(calculate_fight_hp_loss(20, 20, 0), 0)

    def test_roll_fight_rewards_mythical_always_drops_master_ball(self) -> None:
        rewards = roll_fight_rewards("Mythical")
        names = {r.item_name: r.quantity for r in rewards}
        self.assertIn("Master Ball", names)
        self.assertGreaterEqual(names["Master Ball"], 1)


class TestAttackPokemon(IsolatedDbTestCase):
    def setUp(self) -> None:
        super().setUp()
        db.add_owned_pokemon("Bulbasaur")
        db.set_active_pokemon("Bulbasaur")
        self.enemy = db.get_pokemon_by_name("Rattata")
        assert self.enemy is not None
        db.update_pokemon_power(self.enemy.id, 20.0)
        self.enemy = db.get_pokemon_by_name("Rattata")
        assert self.enemy is not None

    def test_attack_aborts_when_hp_insufficient_for_expected_damage(self) -> None:
        bulba = db.get_owned_pokemon_by_name("Bulbasaur")
        assert bulba is not None
        # Bulbasaur Lv.1 Starter has max_hp=26, attack=26 vs enemy power=20 -> expected_hp_loss=17
        expected_loss = calculate_fight_hp_loss(bulba.max_hp, 26, 20)
        self.assertGreater(expected_loss, 10)

        # Set HP <= expected_loss so fight must be blocked
        db.update_owned_pokemon_hp(bulba.pokemon_id, expected_loss)
        db.update_owned_pokemon_buffs(bulba.pokemon_id, "+Attack")
        # Even with +Attack, attack=30 vs enemy=20 -> loss = 14; set hp=5 to guarantee block
        db.update_owned_pokemon_hp(bulba.pokemon_id, 5)

        result = attack_pokemon(self.enemy)
        self.assertFalse(result.success)
        self.assertIn("не хватает здоровья", result.error_message)
        self.assertEqual(result.rewards, [])
        self.assertEqual(result.new_power, 20.0)

        # Verify nothing was mutated in DB
        enemy_after = db.get_pokemon_by_name("Rattata")
        bulba_after = db.get_owned_pokemon_by_name("Bulbasaur")
        assert enemy_after is not None and bulba_after is not None
        self.assertEqual(enemy_after.power, 20.0)
        self.assertEqual(bulba_after.hp, 5)
        self.assertEqual(bulba_after.buffs, "+Attack")
        self.assertEqual(db.get_inventory(), [])

    def test_successful_attack_scales_power_clears_combat_buffs_and_grants_rewards(self) -> None:
        bulba = db.get_owned_pokemon_by_name("Bulbasaur")
        assert bulba is not None
        db.update_owned_pokemon_buffs(bulba.pokemon_id, "+Attack, Life Orb, Amulet Coin:500")

        # Prevent debuff roll (< 0.40) and guarantee 2 Poke Balls reward
        with (
            patch.object(fight.random, "random", return_value=0.99),
            patch.object(fight.random, "randint", return_value=2),
        ):
            result = attack_pokemon(self.enemy)

        self.assertTrue(result.success)
        self.assertEqual(result.old_power, 20.0)
        self.assertAlmostEqual(result.new_power, round(20.0 * FIGHT_POWER_MULTIPLIER, 4))
        self.assertEqual(result.debuff_applied, "")
        self.assertEqual(len(result.rewards), 1)
        self.assertEqual(result.rewards[0].quantity, 2)

        enemy_after = db.get_pokemon_by_name("Rattata")
        bulba_after = db.get_owned_pokemon_by_name("Bulbasaur")
        assert enemy_after is not None and bulba_after is not None
        self.assertAlmostEqual(enemy_after.power, round(20.0 * FIGHT_POWER_MULTIPLIER, 4))
        # +Attack and Life Orb cleared; Amulet Coin preserved
        self.assertEqual(bulba_after.buffs, "Amulet Coin:500")
        self.assertLess(bulba_after.hp, bulba.max_hp)

        inv_ball = db.get_inventory_item("Poke Ball")
        assert inv_ball is not None
        self.assertEqual(inv_ball.quantity, 2)

    def test_passive_items_quick_claw_leftovers_focus_sash_everstone_choice_scarf(self) -> None:
        bulba = db.get_owned_pokemon_by_name("Bulbasaur")
        assert bulba is not None
        db.update_owned_pokemon_buffs(
            bulba.pokemon_id,
            (
                "+Attack, Quick Claw:3, Leftovers:5, Focus Sash:4, "
                "Everstone:3, Choice Scarf:3, Choice Band:2"
            ),
        )
        # Set slightly below full HP so Leftovers healing is observable even on Quick Claw dodge
        db.update_owned_pokemon_hp(bulba.pokemon_id, bulba.max_hp - 3)

        # random() = 0.1 triggers Quick Claw dodge (<0.50); Focus Sash blocks debuff (<0.40)
        with (
            patch.object(fight.random, "random", return_value=0.1),
            patch.object(fight.random, "randint", return_value=2),
        ):
            result = attack_pokemon(self.enemy)

        self.assertTrue(result.success)
        self.assertEqual(result.hp_lost, 0)
        self.assertEqual(result.remaining_hp, bulba.max_hp)  # Leftovers healed the missing 3 HP
        self.assertEqual(result.debuff_applied, "")  # Focus Sash blocked debuff
        # Choice Scarf multiplied 2 -> round(2 * 1.5) = 3
        self.assertEqual(result.rewards[0].quantity, 3)

        bulba_after = db.get_owned_pokemon_by_name("Bulbasaur")
        assert bulba_after is not None
        # Everstone kept +Attack; all timed passives decremented by 1
        self.assertIn("+Attack", bulba_after.buffs)
        self.assertIn("Quick Claw:2", bulba_after.buffs)
        self.assertIn("Leftovers:4", bulba_after.buffs)
        self.assertIn("Focus Sash:3", bulba_after.buffs)
        self.assertIn("Everstone:2", bulba_after.buffs)
        self.assertIn("Choice Scarf:2", bulba_after.buffs)
        self.assertIn("Choice Band:1", bulba_after.buffs)

    def test_debuff_applied_without_focus_sash(self) -> None:
        with (
            patch.object(fight.random, "random", return_value=0.05),
            patch.object(fight.random, "choice", return_value="-Poison"),
            patch.object(fight.random, "randint", return_value=1),
        ):
            result = attack_pokemon(self.enemy)

        self.assertTrue(result.success)
        self.assertEqual(result.debuff_applied, "-Poison")
        bulba_after = db.get_owned_pokemon_by_name("Bulbasaur")
        assert bulba_after is not None
        self.assertIn("-Poison", bulba_after.buffs)


if __name__ == "__main__":
    unittest.main()
