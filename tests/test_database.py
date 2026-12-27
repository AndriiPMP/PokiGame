from __future__ import annotations

import sqlite3
import unittest

import database.db as db
from scripts.code.hp_progression import calculate_max_hp
from tests.helpers import IsolatedDbTestCase


class TestDatabaseInitAndCatalog(IsolatedDbTestCase):
    seed_from_template = False

    def test_init_db_seeds_catalog_shop_and_default_player(self) -> None:
        db.init_db()

        player = db.get_player()
        self.assertEqual(player.id, 1)
        self.assertEqual(player.coins, 0)
        self.assertEqual(player.active_pokemon, "Pikachu")

        all_pokemon = db.get_all_pokemon()
        self.assertEqual(len(all_pokemon), 1025)

        shop_items = db.get_shop_items()
        self.assertGreater(len(shop_items), 80)

    def test_catalog_stages_and_max_stages_are_consistent(self) -> None:
        db.init_db()

        all_pokemon = db.get_all_pokemon()
        for poke in all_pokemon:
            self.assertGreaterEqual(poke.stage, 1, poke.name)
            self.assertGreaterEqual(poke.max_stage, poke.stage, poke.name)
            self.assertLessEqual(poke.max_stage, 3, poke.name)

        bulbasaur = db.get_pokemon_by_name("Bulbasaur")
        pikachu = db.get_pokemon_by_name("Pikachu")
        mewtwo = db.get_pokemon_by_name("Mewtwo")
        tandemaus = db.get_pokemon_by_name("Tandemaus")

        assert bulbasaur is not None
        assert pikachu is not None
        assert mewtwo is not None
        assert tandemaus is not None

        self.assertEqual((bulbasaur.stage, bulbasaur.max_stage), (1, 3))
        self.assertEqual((pikachu.stage, pikachu.max_stage), (2, 3))
        self.assertEqual((mewtwo.stage, mewtwo.max_stage), (1, 1))
        self.assertEqual((tandemaus.stage, tandemaus.max_stage), (1, 2))
        self.assertEqual(db.get_pokemon_by_id(pikachu.id), pikachu)

    def test_init_db_syncs_stale_owned_pokemon_hp(self) -> None:
        db.init_db()
        self.assertTrue(db.add_owned_pokemon("Tandemaus"))
        owned = db.get_owned_pokemon_by_name("Tandemaus")
        assert owned is not None

        # Simulate legacy DB row where level increased to 2 but max_hp remained 20
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE owned_pokemon SET level = 2, hp = 20, max_hp = 20 WHERE id = ?",
                (owned.id,),
            )

        db.init_db()
        synced = db.get_owned_pokemon_by_name("Tandemaus")
        assert synced is not None
        expected_max = calculate_max_hp(2, "Common", stage=1)
        self.assertEqual(synced.max_hp, expected_max)
        self.assertEqual(synced.hp, expected_max)


class TestDatabaseOperations(IsolatedDbTestCase):
    def test_player_coins_and_active_pokemon(self) -> None:
        self.assertEqual(db.get_coins(), 0)
        self.assertEqual(db.set_coins(150), 150)
        self.assertEqual(db.set_coins(-50), 0)
        self.assertEqual(db.add_coins(40), 40)
        self.assertEqual(db.add_coins(-100), 0)

        db.set_active_pokemon("Bulbasaur")
        self.assertEqual(db.get_player().active_pokemon, "Bulbasaur")

    def test_owned_pokemon_crud_hp_and_progress(self) -> None:
        self.assertFalse(db.has_pokemon("Bulbasaur"))
        self.assertTrue(db.add_owned_pokemon("Bulbasaur"))
        self.assertFalse(db.add_owned_pokemon("Bulbasaur"))
        self.assertFalse(db.add_owned_pokemon("MissingNoDoesNotExist"))
        self.assertTrue(db.has_pokemon("Bulbasaur"))

        owned = db.get_owned_pokemon_by_name("Bulbasaur")
        assert owned is not None
        bulba = db.get_pokemon_by_name("Bulbasaur")
        assert bulba is not None

        expected_lv1_hp = calculate_max_hp(1, bulba.rarity, stage=bulba.stage)
        self.assertEqual(owned.hp, expected_lv1_hp)
        self.assertEqual(owned.max_hp, expected_lv1_hp)

        abilities = db.get_owned_pokemon_abilities(owned.id)
        self.assertEqual([a.ability_name for a in abilities], ["hit"])

        # Take 5 damage, then level up to Lv.5 -> hp increases by max_hp delta
        db.update_owned_pokemon_hp(owned.pokemon_id, expected_lv1_hp - 5)
        db.update_owned_pokemon_progress(owned.pokemon_id, level=5, xp=12)
        updated = db.get_owned_pokemon_by_name("Bulbasaur")
        assert updated is not None
        expected_lv5_hp = calculate_max_hp(5, bulba.rarity, stage=bulba.stage)
        self.assertEqual(updated.level, 5)
        self.assertEqual(updated.xp, 12)
        self.assertEqual(updated.max_hp, expected_lv5_hp)
        self.assertEqual(updated.hp, expected_lv5_hp - 5)

        # HP clamping on update
        db.update_owned_pokemon_hp(owned.pokemon_id, 99999)
        clamped_high = db.get_owned_pokemon_by_name("Bulbasaur")
        assert clamped_high is not None
        self.assertEqual(clamped_high.hp, expected_lv5_hp)

        db.update_owned_pokemon_hp(owned.pokemon_id, -10)
        clamped_low = db.get_owned_pokemon_by_name("Bulbasaur")
        assert clamped_low is not None
        self.assertEqual(clamped_low.hp, 0)

    def test_owned_abilities_buffs_and_friendship(self) -> None:
        db.add_owned_pokemon("Charmander")
        owned = db.get_owned_pokemon_by_name("Charmander")
        assert owned is not None

        self.assertTrue(db.add_owned_pokemon_ability(owned.id, "Ember", element="Fire"))
        self.assertFalse(db.add_owned_pokemon_ability(owned.id, "Ember", element="Fire"))
        db.update_owned_pokemon_ability_progress(owned.id, "Ember", level=3, xp=15)

        abilities = {a.ability_name: a for a in db.get_owned_pokemon_abilities(owned.id)}
        self.assertIn("Ember", abilities)
        self.assertEqual(abilities["Ember"].element, "Fire")
        self.assertEqual(abilities["Ember"].level, 3)
        self.assertEqual(abilities["Ember"].xp, 15)

        refreshed = db.get_owned_pokemon_by_name("Charmander")
        assert refreshed is not None
        self.assertIn("Ember", refreshed.ability)

        db.update_owned_pokemon_buffs(owned.pokemon_id, "+Attack, Amulet Coin:500")
        self.assertEqual(
            db.get_owned_pokemon_by_name("Charmander").buffs,  # type: ignore[union-attr]
            "+Attack, Amulet Coin:500",
        )
        db.clear_owned_pokemon_buffs(owned.pokemon_id)
        self.assertEqual(
            db.get_owned_pokemon_by_name("Charmander").buffs,  # type: ignore[union-attr]
            "",
        )

        db.update_owned_pokemon_friendship(owned.pokemon_id, 12, 45)
        refreshed2 = db.get_owned_pokemon_by_name("Charmander")
        assert refreshed2 is not None
        self.assertEqual(refreshed2.friendship_level, 12)
        self.assertEqual(refreshed2.friendship_xp, 45)

    def test_inventory_operations_and_categories(self) -> None:
        self.assertEqual(db.get_item_category("Pomeg Berry", "items/Pomeg Berry.png"), "fruits")
        self.assertEqual(db.get_item_category("Protein", "items/Protein.png"), "supplements")
        self.assertEqual(db.get_item_category("Rare Candy", "items/Rare Candy.png"), "rare_candy")
        self.assertEqual(db.get_item_category("Poke Ball", "pokeballs/Poke Ball.png"), "pokeballs")

        self.assertEqual(
            db.add_inventory_item("Poke Ball", 3, "pokeballs", "pokeballs/Poke Ball.png"), 3
        )
        self.assertEqual(db.add_inventory_item("Poke Ball", 2), 5)
        self.assertEqual(db.add_inventory_item("Poke Ball", 0), 5)

        item = db.get_inventory_item("Poke Ball")
        assert item is not None
        self.assertEqual(item.quantity, 5)
        self.assertEqual(item.category, "pokeballs")

        self.assertFalse(db.remove_inventory_item("Poke Ball", 6))
        self.assertTrue(db.remove_inventory_item("Poke Ball", 2))
        self.assertEqual(db.get_inventory_item("Poke Ball").quantity, 3)  # type: ignore[union-attr]
        self.assertTrue(db.remove_inventory_item("Poke Ball", 3))
        self.assertIsNone(db.get_inventory_item("Poke Ball"))
        self.assertEqual(db.get_inventory(), [])

    def test_evolve_owned_pokemon_updates_species_hp_and_active_player(self) -> None:
        db.add_owned_pokemon("Pichu")
        db.set_active_pokemon("Pichu")
        pichu = db.get_owned_pokemon_by_name("Pichu")
        assert pichu is not None

        db.update_owned_pokemon_progress(pichu.pokemon_id, level=5, xp=10)
        pichu = db.get_owned_pokemon_by_name("Pichu")
        assert pichu is not None
        # Half HP before evolving
        db.update_owned_pokemon_hp(pichu.pokemon_id, pichu.max_hp // 2)

        self.assertTrue(db.evolve_owned_pokemon(pichu.id, "Pikachu"))
        self.assertFalse(db.has_pokemon("Pichu"))
        self.assertTrue(db.has_pokemon("Pikachu"))
        self.assertEqual(db.get_player().active_pokemon, "Pikachu")

        pikachu_owned = db.get_owned_pokemon_by_name("Pikachu")
        pikachu_cat = db.get_pokemon_by_name("Pikachu")
        assert pikachu_owned is not None and pikachu_cat is not None
        expected_max = calculate_max_hp(5, pikachu_cat.rarity, stage=pikachu_cat.stage)
        self.assertEqual(pikachu_owned.level, 5)
        self.assertEqual(pikachu_owned.xp, 10)
        self.assertEqual(pikachu_owned.max_hp, expected_max)
        self.assertGreater(pikachu_owned.hp, 0)
        self.assertLess(pikachu_owned.hp, expected_max)

        # Cannot evolve into a species already owned
        db.add_owned_pokemon("Raichu")
        self.assertFalse(db.evolve_owned_pokemon(pikachu_owned.id, "Raichu"))

    def test_shop_price_and_pokemon_power_updates(self) -> None:
        poke = db.get_pokemon_by_name("Bulbasaur")
        assert poke is not None
        self.assertEqual(db.update_pokemon_power(poke.id, 123.45), 123.45)
        self.assertEqual(db.update_pokemon_power(poke.id, -5.0), 0.0)

        self.assertTrue(db.set_shop_item_price("Poke Ball", 25))
        ball = db.get_shop_item_by_name("Poke Ball")
        assert ball is not None
        self.assertEqual(ball.price, 25)
        self.assertFalse(db.set_shop_item_price("NonExistentShopItem", 10))


if __name__ == "__main__":
    unittest.main()
