from __future__ import annotations

from aqt.qt import QDialog, QMessageBox, QWidget

try:
    from ...database import InventoryItem, get_item_category
    from .item_scripts import use_friendship_fruit, use_supplement
    from .use_item import use_evolution_stone_item, use_pokeball_item, use_tm_item
except ImportError:
    from database import InventoryItem, get_item_category
    from scripts.code.item_scripts import use_friendship_fruit, use_supplement
    from scripts.code.use_item import use_evolution_stone_item, use_pokeball_item, use_tm_item


def route_item_use(
    item: InventoryItem,
    parent: QWidget | None = None,
) -> QDialog | None:
    """Route an inventory item use action to the appropriate handler by category."""
    category = item.category or get_item_category(item.item_name, item.asset_path)

    match category:
        case "pokeballs":
            return use_pokeball_item(item, parent=parent)
        case "tms":
            return use_tm_item(item, parent=parent)
        case "stones":
            return use_evolution_stone_item(item, parent=parent)
        case "fruits":
            result = use_friendship_fruit(item)
            QMessageBox.information(
                parent,
                item.item_name,
                result.message,
                QMessageBox.StandardButton.Ok,
            )
            return None
        case "supplements":
            result = use_supplement(item)
            QMessageBox.information(
                parent,
                item.item_name,
                result.message,
                QMessageBox.StandardButton.Ok,
            )
            return None
        case "rare_candy":
            return None
        case "equipment":
            return None
        case "medicine":
            return None
        case "battle_items":
            return None
        case _:
            return None
