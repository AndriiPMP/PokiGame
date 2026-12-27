from __future__ import annotations

import unittest
from unittest.mock import patch

from aqt.qt import QLabel, QMessageBox, QPushButton

import database.db as db
import scripts.windows.fight_window.fight_window as fight_window_mod
from database.models import InventoryItem
from scripts.code.item_router import route_item_use
from scripts.windows.bag_window.bag_window import BagItemCard, BagWindow
from scripts.windows.fight_window.fight_window import (
    FightWindow,
    _get_active_pokemon_fight_state,
)
from scripts.windows.get_pokemons.get_window import GetWindow, OpenedPokemonEntry
from scripts.windows.main_window.main_window import PokeDonsWindow
from scripts.windows.pokemon_stats.pokemon_stats_window import (
    PokemonStatsWindow,
    _get_evolution_stage_bounds,
)
from scripts.windows.shop_window.shop_window import ShopWindow
from tests.helpers import IsolatedDbTestCase, get_qapp


class TestWindowsUI(IsolatedDbTestCase):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.app = get_qapp()

    def test_bag_item_card_shows_use_all_button_only_for_pokeballs(self) -> None:
        ball = InventoryItem(1, "Poke Ball", 5, "pokeballs", "pokeballs/Poke Ball.png")
        potion = InventoryItem(2, "Potion", 3, "medicine", "medicine/Potion.png")
        stone = InventoryItem(3, "Fire Stone", 2, "stones", "stones/Fire Stone.png")

        ball_card = BagItemCard(ball, lambda _: None, lambda _: None)
        potion_card = BagItemCard(potion, lambda _: None, lambda _: None)
        stone_card = BagItemCard(stone, lambda _: None, lambda _: None)

        self.assertEqual(
            [b.text() for b in ball_card.findChildren(QPushButton)],
            ["Использовать", "Все"],
        )
        self.assertEqual(
            [b.text() for b in potion_card.findChildren(QPushButton)],
            ["Использовать"],
        )
        self.assertEqual(
            [b.text() for b in stone_card.findChildren(QPushButton)],
            ["Использовать"],
        )

    def test_bag_window_empty_and_populated_refresh(self) -> None:
        bag = BagWindow()
        self.assertFalse(bag._empty_label.isHidden())
        self.assertTrue(bag._scroll_area.isHidden())

        db.add_inventory_item("Poke Ball", 4, "pokeballs", "pokeballs/Poke Ball.png")
        bag.refresh()
        self.assertTrue(bag._empty_label.isHidden())
        self.assertFalse(bag._scroll_area.isHidden())
        self.assertEqual(bag._grid_layout.count(), 1)
        bag.close()

    def test_get_window_orders_new_first_and_displays_badges(self) -> None:
        p1 = db.get_pokemon_by_name("Bulbasaur")
        p2 = db.get_pokemon_by_name("Rattata")
        p3 = db.get_pokemon_by_name("Eevee")
        assert p1 is not None and p2 is not None and p3 is not None

        entries = [
            OpenedPokemonEntry(pokemon=p2, is_new=False, gained_xp=24, xp_percent=120, new_level=2),
            OpenedPokemonEntry(
                pokemon=p3,
                is_new=False,
                gained_xp=10,
                xp_percent=50,
                new_level=1,
                badge_text="+50% XP ×1.5",
            ),
            OpenedPokemonEntry(pokemon=p1, is_new=True, gained_xp=0, xp_percent=0, new_level=1),
        ]

        win = GetWindow(pokeball_name="Poke Ball (×5)", entries=entries)
        self.assertEqual([e.pokemon.name for e in win._entries], ["Bulbasaur", "Rattata", "Eevee"])
        self.assertEqual(win._title_label.text(), "Открыт Poke Ball (×5)")

        label_texts = {lbl.text() for lbl in win.findChildren(QLabel)}
        self.assertIn("NEW", label_texts)
        self.assertIn("+120% XP", label_texts)
        self.assertIn("+50% XP ×1.5", label_texts)
        win.close()

    def test_main_window_buffs_panel_is_on_left_side(self) -> None:
        db.add_owned_pokemon("Pikachu")
        db.set_active_pokemon("Pikachu")
        pika = db.get_owned_pokemon_by_name("Pikachu")
        assert pika is not None
        db.update_owned_pokemon_buffs(
            pika.pokemon_id,
            "Amulet Coin:500, Lucky Egg:10, Shell Bell:500",
        )

        win = PokeDonsWindow()
        win.show()
        self.app.processEvents()

        buffs_x = win._buffs_container.mapTo(win, win._buffs_container.rect().topLeft()).x()
        sprite_x = win._sprite_label.mapTo(win, win._sprite_label.rect().topLeft()).x()
        self.assertLess(buffs_x, sprite_x)
        self.assertEqual(win._buffs_layout.count(), 3)
        win.close()

    def test_pokemon_stats_window_evolution_bounds_badge(self) -> None:
        db.add_owned_pokemon("Bulbasaur")
        db.add_owned_pokemon("Pikachu")
        db.add_owned_pokemon("Mewtwo")

        bulba = db.get_owned_pokemon_by_name("Bulbasaur")
        pika = db.get_owned_pokemon_by_name("Pikachu")
        mewtwo = db.get_owned_pokemon_by_name("Mewtwo")
        assert bulba is not None and pika is not None and mewtwo is not None

        self.assertEqual(_get_evolution_stage_bounds(bulba.pokemon_id), (1, 3))
        self.assertEqual(_get_evolution_stage_bounds(pika.pokemon_id), (2, 3))
        self.assertEqual(_get_evolution_stage_bounds(mewtwo.pokemon_id), (1, 1))

        stats_win = PokemonStatsWindow(pika)
        labels = {lbl.text() for lbl in stats_win.findChildren(QLabel)}
        self.assertIn("EVL. 2/3", labels)
        stats_win.close()

    def test_shop_window_displays_and_updates_coins_on_purchase(self) -> None:
        db.set_coins(100)
        purchase_called = []
        shop = ShopWindow(on_purchase=lambda: purchase_called.append(True))
        self.assertEqual(shop._coins_label.text(), "100")

        ball = db.get_shop_item_by_name("Poke Ball")
        assert ball is not None
        shop._handle_buy(ball)
        self.assertEqual(shop._coins_label.text(), str(100 - (ball.price or 0)))
        self.assertEqual(purchase_called, [True])
        shop.close()

    def test_fight_window_state_and_low_hp_dialog(self) -> None:
        db.add_owned_pokemon("Bulbasaur")
        db.set_active_pokemon("Bulbasaur")
        bulba = db.get_owned_pokemon_by_name("Bulbasaur")
        assert bulba is not None

        atk, debuffed = _get_active_pokemon_fight_state()
        self.assertGreater(atk, 0)
        self.assertFalse(debuffed)

        db.update_owned_pokemon_buffs(bulba.pokemon_id, "-Poison")
        atk_debuffed, debuffed_flag = _get_active_pokemon_fight_state()
        self.assertEqual(atk_debuffed, 0)
        self.assertTrue(debuffed_flag)

        # Clear debuff, drop HP to 1 -> attacking enemy triggers QMessageBox.warning
        db.clear_owned_pokemon_buffs(bulba.pokemon_id)
        db.update_owned_pokemon_hp(bulba.pokemon_id, 1)
        enemy = db.get_pokemon_by_name("Rattata")
        assert enemy is not None
        db.update_pokemon_power(enemy.id, 20.0)
        enemy = db.get_pokemon_by_name("Rattata")
        assert enemy is not None

        with (
            patch.object(fight_window_mod, "get_all_pokemon", return_value=[enemy]),
            patch.object(QMessageBox, "information") as mock_info,
        ):
            fight_win = FightWindow()
            fight_win._on_pokemon_clicked(enemy)
            mock_info.assert_called_once()
            self.assertIn("не хватает здоровья", mock_info.call_args.args[2])
            fight_win.close()

    def test_item_router_dispatches_equipment_and_choose_windows(self) -> None:
        db.add_owned_pokemon("Pikachu")
        db.set_active_pokemon("Pikachu")
        db.add_inventory_item("Amulet Coin", 1, "equipment", "equipment/Amulet Coin.png")
        db.add_inventory_item("Pomeg Berry", 1, "fruits", "items/Pomeg Berry.png")

        ac_item = InventoryItem(1, "Amulet Coin", 1, "equipment", "equipment/Amulet Coin.png")
        with patch.object(QMessageBox, "information") as mock_info:
            res = route_item_use(ac_item)
            self.assertIsNone(res)
            mock_info.assert_called_once()

        pika = db.get_owned_pokemon_by_name("Pikachu")
        assert pika is not None
        self.assertIn("Amulet Coin:500", pika.buffs)

        berry = InventoryItem(2, "Pomeg Berry", 1, "fruits", "items/Pomeg Berry.png")
        choose_win = route_item_use(berry)
        self.assertIsNotNone(choose_win)
        if choose_win is not None:
            choose_win.close()


if __name__ == "__main__":
    unittest.main()
