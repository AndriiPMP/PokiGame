from __future__ import annotations

from dataclasses import dataclass

try:
    from ...database import ShopItem, add_coins, add_inventory_item, get_coins, get_item_category
except ImportError:
    from database import ShopItem, add_coins, add_inventory_item, get_coins, get_item_category


@dataclass
class PurchaseResult:
    success: bool
    message: str
    remaining_coins: int
    new_quantity: int = 0


def buy_shop_item(item: ShopItem) -> PurchaseResult:
    coins = get_coins()
    if item.price is None:
        return PurchaseResult(
            success=False,
            message=f"Цена для {item.name} ещё не установлена.",
            remaining_coins=coins,
        )

    if coins < item.price:
        return PurchaseResult(
            success=False,
            message=(f"Недостаточно монет для {item.name}: нужно {item.price}, у вас {coins}."),
            remaining_coins=coins,
        )

    remaining_coins = add_coins(-item.price)
    category = get_item_category(item.name, item.asset_path)
    new_quantity = add_inventory_item(
        item_name=item.name,
        quantity=1,
        category=category,
        asset_path=item.asset_path,
    )
    return PurchaseResult(
        success=True,
        message=f"Куплено: {item.name} (в рюкзаке: {new_quantity})",
        remaining_coins=remaining_coins,
        new_quantity=new_quantity,
    )
