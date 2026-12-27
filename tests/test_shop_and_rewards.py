from __future__ import annotations

import types
import unittest
from unittest.mock import patch

import database.db as db
from database.models import ShopItem
from scripts.code import review_rewards
from scripts.code.shop_purchase import buy_shop_item
from scripts.code.timer_rewards import (
    SECONDS_PER_COIN,
    calculate_timer_coins,
    claim_timer_rewards,
)
from tests.helpers import IsolatedDbTestCase


class TestShopPurchase(IsolatedDbTestCase):
    def test_buy_shop_item_success_and_inventory_category(self) -> None:
        db.set_coins(100)
        berry = db.get_shop_item_by_name("Pomeg Berry")
        assert berry is not None

        res = buy_shop_item(berry)
        self.assertTrue(res.success)
        self.assertEqual(res.remaining_coins, 100 - (berry.price or 0))
        self.assertEqual(res.new_quantity, 1)
        self.assertEqual(db.get_coins(), res.remaining_coins)

        inv = db.get_inventory_item("Pomeg Berry")
        assert inv is not None
        self.assertEqual(inv.category, "fruits")
        self.assertEqual(inv.quantity, 1)

    def test_buy_shop_item_fails_on_insufficient_coins_or_missing_price(self) -> None:
        db.set_coins(5)
        ball = db.get_shop_item_by_name("Poke Ball")
        assert ball is not None

        res = buy_shop_item(ball)
        self.assertFalse(res.success)
        self.assertEqual(res.remaining_coins, 5)
        self.assertIsNone(db.get_inventory_item("Poke Ball"))

        unpriced = ShopItem(id=999, name="Mystery", asset_path="", price=None)
        res_unpriced = buy_shop_item(unpriced)
        self.assertFalse(res_unpriced.success)


class TestTimerRewards(IsolatedDbTestCase):
    def test_calculate_and_claim_timer_coins(self) -> None:
        self.assertEqual(calculate_timer_coins(-10), 0)
        self.assertEqual(calculate_timer_coins(SECONDS_PER_COIN - 1), 0)
        self.assertEqual(calculate_timer_coins(SECONDS_PER_COIN * 3 + 5), 3)

        db.set_coins(10)
        res = claim_timer_rewards(55)
        self.assertEqual(res.coins_earned, 5)
        self.assertEqual(res.new_total_coins, 15)
        self.assertEqual(db.get_coins(), 15)

        zero_res = claim_timer_rewards(4)
        self.assertEqual(zero_res.coins_earned, 0)
        self.assertEqual(zero_res.new_total_coins, 15)


class TestReviewRewards(IsolatedDbTestCase):
    def test_calculate_reward_by_card_type_and_ease(self) -> None:
        self.assertEqual(review_rewards.calculate_reward(review_rewards.CARD_TYPE_NEW, 1), 0)
        self.assertEqual(review_rewards.calculate_reward(review_rewards.CARD_TYPE_NEW, 3), 5)
        self.assertEqual(review_rewards.calculate_reward(review_rewards.CARD_TYPE_REV, 3), 3)
        self.assertEqual(review_rewards.calculate_reward(1, 3), 1)

    def test_registered_hooks_apply_amulet_coin_and_shell_bell(self) -> None:
        db.add_owned_pokemon("Pikachu")
        db.set_active_pokemon("Pikachu")
        pika = db.get_owned_pokemon_by_name("Pikachu")
        assert pika is not None
        db.update_owned_pokemon_hp(pika.pokemon_id, 10)
        db.update_owned_pokemon_buffs(pika.pokemon_id, "Amulet Coin:2, Shell Bell:2")

        will_hooks = []
        did_hooks = []
        fake_hooks = types.SimpleNamespace(
            reviewer_will_answer_card=will_hooks,
            reviewer_did_answer_card=did_hooks,
        )
        updated_totals: list[int] = []

        with (
            patch.object(review_rewards, "gui_hooks", fake_hooks),
            patch.object(review_rewards, "_registered", False),
        ):
            review_rewards._pending_card_types.clear()
            review_rewards.register_review_rewards(on_coins_updated=updated_totals.append)

            card = types.SimpleNamespace(id=101, type=review_rewards.CARD_TYPE_NEW)
            will_hooks[0]((True, 3), None, card)
            # Simulate Anki flipping card.type after answering
            card.type = 1
            did_hooks[0](None, card, 3)

            # New card (5) * Amulet Coin (2) = 10 coins; Shell Bell healed +1 HP
            self.assertEqual(db.get_coins(), 10)
            self.assertEqual(updated_totals, [10])
            pika_after = db.get_owned_pokemon_by_name("Pikachu")
            assert pika_after is not None
            self.assertEqual(pika_after.hp, 11)
            self.assertIn("Amulet Coin:1", pika_after.buffs)
            self.assertIn("Shell Bell:1", pika_after.buffs)

            # Answering Again (ease=1): 0 coins, Shell Bell should NOT heal or decrement
            card2 = types.SimpleNamespace(id=102, type=review_rewards.CARD_TYPE_REV)
            will_hooks[0]((True, 1), None, card2)
            did_hooks[0](None, card2, 1)
            self.assertEqual(db.get_coins(), 10)
            pika_after2 = db.get_owned_pokemon_by_name("Pikachu")
            assert pika_after2 is not None
            self.assertEqual(pika_after2.hp, 11)
            self.assertIn("Shell Bell:1", pika_after2.buffs)


if __name__ == "__main__":
    unittest.main()
