from __future__ import annotations

import unittest

import database.db as db
from database.models import InventoryItem
from scripts.code.item_scripts.amulet_coin import (
    AMULET_COIN_DURATION_CARDS,
    consume_amulet_coin_card,
    get_amulet_coin_remaining,
    use_amulet_coin,
)
from scripts.code.item_scripts.battle_items import get_battle_item_candidates, use_battle_item
from scripts.code.item_scripts.exp_share import (
    get_exp_share_candidates,
    get_exp_share_source,
    use_exp_share,
)
from scripts.code.item_scripts.friendship_fruit import (
    MAX_FRIENDSHIP_LEVEL,
    apply_friendship_xp,
    friendship_xp_required_for_next_level,
    get_fruit_candidates,
    use_friendship_fruit,
)
from scripts.code.item_scripts.life_orb import has_life_orb, use_life_orb
from scripts.code.item_scripts.lucky_egg import (
    LUCKY_EGG_MAX_USES,
    consume_lucky_egg_use,
    get_lucky_egg_remaining,
    use_lucky_egg,
)
from scripts.code.item_scripts.medicine import get_medicine_candidates, use_medicine
from scripts.code.item_scripts.passive_items import (
    EVERSTONE_MAX_FIGHTS,
    FOCUS_SASH_MAX_FIGHTS,
    get_timed_buff_remaining,
    use_passive_item,
)
from scripts.code.item_scripts.quick_claw import (
    QUICK_CLAW_MAX_FIGHTS,
    get_quick_claw_remaining,
    use_quick_claw,
)
from scripts.code.item_scripts.rare_candy import get_rare_candy_candidates, use_rare_candy
from scripts.code.item_scripts.shell_bell import (
    SHELL_BELL_DURATION_CARDS,
    consume_shell_bell_card,
    get_shell_bell_remaining,
    use_shell_bell,
)
from scripts.code.item_scripts.soothe_bell import (
    SOOTHE_BELL_MAX_USES,
    get_soothe_bell_remaining,
    use_soothe_bell,
)
from scripts.code.item_scripts.supplements import get_supplement_candidates, use_supplement
from tests.helpers import IsolatedDbTestCase


class TestFriendshipSupplementsAndRareCandy(IsolatedDbTestCase):
    def setUp(self) -> None:
        super().setUp()
        db.add_owned_pokemon("Pikachu")
        db.set_active_pokemon("Pikachu")

    def test_friendship_curve_totals_10000_and_caps_at_25(self) -> None:
        total = sum(
            friendship_xp_required_for_next_level(lvl) for lvl in range(MAX_FRIENDSHIP_LEVEL)
        )
        self.assertEqual(total, 10000)
        self.assertEqual(friendship_xp_required_for_next_level(MAX_FRIENDSHIP_LEVEL), 0)

        res = apply_friendship_xp(0, 0, 250)
        # Lv.0 needs 100, Lv.1 needs 125 -> Lv.2 with 25 XP
        self.assertEqual((res.new_level, res.xp, res.levels_gained), (2, 25, 2))

        capped = apply_friendship_xp(24, 0, 5000)
        self.assertEqual((capped.new_level, capped.xp), (MAX_FRIENDSHIP_LEVEL, 0))

    def test_friendship_fruit_with_and_without_soothe_bell(self) -> None:
        db.add_inventory_item("Pomeg Berry", 2, "fruits", "items/Pomeg Berry.png")
        db.add_inventory_item("Soothe Bell", 1, "equipment", "equipment/Soothe Bell.png")

        self.assertEqual(len(get_fruit_candidates()), 1)

        berry = InventoryItem(1, "Pomeg Berry", 2, "fruits", "items/Pomeg Berry.png")
        r1 = use_friendship_fruit(berry)
        self.assertTrue(r1.success)
        self.assertEqual(r1.gained_xp, 50)
        self.assertEqual(r1.friendship_xp, 50)

        # Equip Soothe Bell -> next berry gives 75 XP (50 * 1.5), reaching Lv.1 + 25 XP
        bell = InventoryItem(2, "Soothe Bell", 1, "equipment", "equipment/Soothe Bell.png")
        bell_res = use_soothe_bell(bell)
        self.assertTrue(bell_res.success)
        self.assertEqual(bell_res.remaining_uses, SOOTHE_BELL_MAX_USES)

        r2 = use_friendship_fruit(berry)
        self.assertTrue(r2.success)
        self.assertEqual(r2.gained_xp, 75)
        self.assertEqual((r2.new_level, r2.friendship_xp), (1, 25))

        pika = db.get_owned_pokemon_by_name("Pikachu")
        assert pika is not None
        self.assertEqual(get_soothe_bell_remaining(pika.buffs), SOOTHE_BELL_MAX_USES - 1)

    def test_supplement_adds_unique_buff_and_friendship(self) -> None:
        db.add_inventory_item("Protein", 2, "supplements", "items/Protein.png")
        item = InventoryItem(1, "Protein", 2, "supplements", "items/Protein.png")

        self.assertEqual(len(get_supplement_candidates("Protein")), 1)
        r1 = use_supplement(item)
        self.assertTrue(r1.success)
        self.assertEqual(r1.buff_added, "+Attack")
        self.assertEqual(r1.gained_xp, 55)

        # Second Protein on same Pokémon is rejected (non-stacking)
        self.assertEqual(get_supplement_candidates("Protein"), [])
        r2 = use_supplement(item)
        self.assertFalse(r2.success)
        self.assertIn("Уже применено", r2.message)

    def test_rare_candy_cost_scaling_and_level_up(self) -> None:
        pika = db.get_owned_pokemon_by_name("Pikachu")
        assert pika is not None
        db.update_owned_pokemon_progress(pika.pokemon_id, level=3, xp=10)
        db.add_inventory_item("Rare Candy", 2, "rare_candy", "items/Rare Candy.png")
        candy = InventoryItem(1, "Rare Candy", 2, "rare_candy", "items/Rare Candy.png")

        # Needs 3 candies for Lv.3 -> Lv.4, only 2 available
        self.assertEqual(get_rare_candy_candidates(), [])
        fail = use_rare_candy(candy)
        self.assertFalse(fail.success)

        db.add_inventory_item("Rare Candy", 1, "rare_candy", "items/Rare Candy.png")
        self.assertEqual(len(get_rare_candy_candidates()), 1)
        ok = use_rare_candy(candy)
        self.assertTrue(ok.success)
        self.assertEqual(ok.candies_used, 3)
        self.assertEqual((ok.old_level, ok.new_level), (3, 4))
        self.assertEqual(ok.gained_friendship_xp, 105)
        self.assertIsNone(db.get_inventory_item("Rare Candy"))

        pika_after = db.get_owned_pokemon_by_name("Pikachu")
        assert pika_after is not None
        self.assertEqual(pika_after.level, 4)
        self.assertGreater(pika_after.max_hp, pika.max_hp)


class TestBattleMedicineExpShareAndPassives(IsolatedDbTestCase):
    def setUp(self) -> None:
        super().setUp()
        db.add_owned_pokemon("Pikachu")
        db.add_owned_pokemon("Bulbasaur")
        db.set_active_pokemon("Pikachu")

    def test_battle_item_applies_unique_combat_buff(self) -> None:
        db.add_inventory_item("X Attack", 2, "battle_items", "battle_items/X Attack.png")
        item = InventoryItem(1, "X Attack", 2, "battle_items", "battle_items/X Attack.png")

        self.assertEqual(len(get_battle_item_candidates("X Attack")), 2)
        res = use_battle_item(item)
        self.assertTrue(res.success)
        self.assertEqual(res.buff_added, "+X-Attack")

        dup = use_battle_item(item)
        self.assertFalse(dup.success)
        self.assertEqual(len(get_battle_item_candidates("X Attack")), 1)

    def test_medicine_heal_cleanse_and_revive(self) -> None:
        pika = db.get_owned_pokemon_by_name("Pikachu")
        assert pika is not None
        db.update_owned_pokemon_hp(pika.pokemon_id, 5)
        db.update_owned_pokemon_buffs(pika.pokemon_id, "+Attack, -Poison, Amulet Coin:50")

        db.add_inventory_item("Potion", 1, "medicine", "medicine/Potion.png")
        db.add_inventory_item("Full Heal", 1, "medicine", "medicine/Full Heal.png")
        db.add_inventory_item("Revive", 1, "medicine", "medicine/Revive.png")
        db.add_inventory_item("Full Restore", 1, "medicine", "medicine/Full Restore.png")

        # Revive cannot be used on living Pokémon
        self.assertEqual(get_medicine_candidates("Revive"), [])
        self.assertFalse(
            use_medicine(InventoryItem(3, "Revive", 1, "medicine", "medicine/Revive.png")).success
        )

        # Potion heals up to +20 HP (clamped to max_hp)
        r_pot = use_medicine(InventoryItem(1, "Potion", 1, "medicine", "medicine/Potion.png"))
        self.assertTrue(r_pot.success)
        self.assertEqual(r_pot.new_hp, min(pika.max_hp, 25))

        # Full Heal removes ONLY negative debuffs, preserves +Attack and Amulet Coin
        r_fh = use_medicine(InventoryItem(2, "Full Heal", 1, "medicine", "medicine/Full Heal.png"))
        self.assertTrue(r_fh.success)
        self.assertTrue(r_fh.debuffs_cleared)
        pika_after = db.get_owned_pokemon_by_name("Pikachu")
        assert pika_after is not None
        self.assertNotIn("-Poison", pika_after.buffs)
        self.assertIn("+Attack", pika_after.buffs)
        self.assertIn("Amulet Coin:50", pika_after.buffs)

        # Faint Pikachu (0 HP) -> Revive restores 50% max_hp
        db.update_owned_pokemon_hp(pika.pokemon_id, 0)
        self.assertEqual(len(get_medicine_candidates("Revive")), 1)
        r_rev = use_medicine(InventoryItem(3, "Revive", 1, "medicine", "medicine/Revive.png"))
        self.assertTrue(r_rev.success)
        self.assertEqual(r_rev.new_hp, max(1, round(pika.max_hp * 0.5)))

        # Full Restore heals to 100% AND clears debuffs
        db.update_owned_pokemon_buffs(pika.pokemon_id, "-Burn")
        r_fr = use_medicine(
            InventoryItem(4, "Full Restore", 1, "medicine", "medicine/Full Restore.png")
        )
        self.assertTrue(r_fr.success)
        self.assertEqual(r_fr.new_hp, pika.max_hp)
        self.assertTrue(r_fr.debuffs_cleared)

    def test_exp_share_transfers_xp_and_levels_target(self) -> None:
        self.assertIsNone(get_exp_share_source())
        self.assertEqual(get_exp_share_candidates(), [])

        pika = db.get_owned_pokemon_by_name("Pikachu")
        bulba = db.get_owned_pokemon_by_name("Bulbasaur")
        assert pika is not None and bulba is not None
        db.update_owned_pokemon_progress(pika.pokemon_id, level=5, xp=25)
        db.add_inventory_item("Exp. Share", 1, "equipment", "equipment/Exp. Share.png")

        source = get_exp_share_source()
        assert source is not None
        self.assertEqual(source.name, "Pikachu")
        self.assertEqual([c.name for c in get_exp_share_candidates()], ["Bulbasaur"])

        item = InventoryItem(1, "Exp. Share", 1, "equipment", "equipment/Exp. Share.png")
        # Cannot transfer to self
        self.assertFalse(use_exp_share(item, source).success)

        res = use_exp_share(item, bulba)
        self.assertTrue(res.success)
        self.assertEqual(res.transferred_xp, 25)
        self.assertEqual(res.target_new_level, 2)

        pika_after = db.get_owned_pokemon_by_name("Pikachu")
        bulba_after = db.get_owned_pokemon_by_name("Bulbasaur")
        assert pika_after is not None and bulba_after is not None
        self.assertEqual(pika_after.xp, 0)
        self.assertEqual((bulba_after.level, bulba_after.xp), (2, 5))

    def test_equipment_passives_activation_dedup_and_consumption(self) -> None:
        # Amulet Coin
        db.add_inventory_item("Amulet Coin", 2, "equipment", "equipment/Amulet Coin.png")
        ac_item = InventoryItem(1, "Amulet Coin", 2, "equipment", "equipment/Amulet Coin.png")
        self.assertTrue(use_amulet_coin(ac_item).success)
        self.assertFalse(use_amulet_coin(ac_item).success)
        self.assertEqual(consume_amulet_coin_card(), 2)
        pika = db.get_owned_pokemon_by_name("Pikachu")
        assert pika is not None
        self.assertEqual(get_amulet_coin_remaining(pika.buffs), AMULET_COIN_DURATION_CARDS - 1)

        # Lucky Egg
        db.add_inventory_item("Lucky Egg", 2, "equipment", "equipment/Lucky Egg.png")
        le_item = InventoryItem(2, "Lucky Egg", 2, "equipment", "equipment/Lucky Egg.png")
        self.assertTrue(use_lucky_egg(le_item).success)
        self.assertFalse(use_lucky_egg(le_item).success)
        pika = db.get_owned_pokemon_by_name("Pikachu")
        assert pika is not None
        updated_buffs = consume_lucky_egg_use(pika.pokemon_id, pika.buffs)
        self.assertEqual(get_lucky_egg_remaining(updated_buffs), LUCKY_EGG_MAX_USES - 1)

        # Shell Bell
        db.add_inventory_item("Shell Bell", 1, "equipment", "equipment/Shell Bell.png")
        sb_item = InventoryItem(3, "Shell Bell", 1, "equipment", "equipment/Shell Bell.png")
        self.assertTrue(use_shell_bell(sb_item).success)
        db.update_owned_pokemon_hp(pika.pokemon_id, 10)
        self.assertTrue(consume_shell_bell_card())
        pika = db.get_owned_pokemon_by_name("Pikachu")
        assert pika is not None
        self.assertEqual(pika.hp, 11)
        self.assertEqual(get_shell_bell_remaining(pika.buffs), SHELL_BELL_DURATION_CARDS - 1)

        # Quick Claw
        db.add_inventory_item("Quick Claw", 1, "equipment", "equipment/Quick Claw.png")
        qc_item = InventoryItem(4, "Quick Claw", 1, "equipment", "equipment/Quick Claw.png")
        self.assertTrue(use_quick_claw(qc_item).success)
        pika = db.get_owned_pokemon_by_name("Pikachu")
        assert pika is not None
        self.assertEqual(get_quick_claw_remaining(pika.buffs), QUICK_CLAW_MAX_FIGHTS)

        # Life Orb halves HP (min 1)
        db.add_inventory_item("Life Orb", 1, "equipment", "equipment/Life Orb.png")
        lo_item = InventoryItem(5, "Life Orb", 1, "equipment", "equipment/Life Orb.png")
        lo_res = use_life_orb(lo_item)
        self.assertTrue(lo_res.success)
        self.assertEqual(lo_res.new_hp, 5)  # 11 // 2 = 5
        pika = db.get_owned_pokemon_by_name("Pikachu")
        assert pika is not None
        self.assertTrue(has_life_orb(pika.buffs))

        # Timed passives via passive_items.py
        db.add_inventory_item("Focus Sash", 1, "equipment", "equipment/Focus Sash.png")
        db.add_inventory_item("Everstone", 1, "equipment", "equipment/Everstone.png")
        self.assertTrue(
            use_passive_item(
                InventoryItem(6, "Focus Sash", 1, "equipment", "equipment/Focus Sash.png")
            ).success
        )
        self.assertTrue(
            use_passive_item(
                InventoryItem(7, "Everstone", 1, "equipment", "equipment/Everstone.png")
            ).success
        )
        pika = db.get_owned_pokemon_by_name("Pikachu")
        assert pika is not None
        self.assertEqual(get_timed_buff_remaining(pika.buffs, "Focus Sash"), FOCUS_SASH_MAX_FIGHTS)
        self.assertEqual(get_timed_buff_remaining(pika.buffs, "Everstone"), EVERSTONE_MAX_FIGHTS)


if __name__ == "__main__":
    unittest.main()
