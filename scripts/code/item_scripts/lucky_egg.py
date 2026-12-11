from __future__ import annotations

from dataclasses import dataclass

try:
    from ....database import (
        InventoryItem,
        get_owned_pokemon_by_name,
        get_player,
        remove_inventory_item,
        update_owned_pokemon_buffs,
    )
except ImportError:
    from database import (
        InventoryItem,
        get_owned_pokemon_by_name,
        get_player,
        remove_inventory_item,
        update_owned_pokemon_buffs,
    )

LUCKY_EGG_ITEM_NAME = "Lucky Egg"
LUCKY_EGG_BUFF_NAME = "Lucky Egg"
LUCKY_EGG_XP_MULTIPLIER = 1.5


@dataclass(frozen=True)
class LuckyEggUseResult:
    success: bool
    message: str
    pokemon_name: str = ""


def has_lucky_egg(buffs: str) -> bool:
    """Return True if `Lucky Egg` is present in `buffs`."""
    return any(part.strip() == LUCKY_EGG_BUFF_NAME for part in buffs.split(",") if part.strip())


def use_lucky_egg(item: InventoryItem) -> LuckyEggUseResult:
    """Apply Lucky Egg directly to the player's active Pokémon (XP ×1.5)."""
    player = get_player()
    owned = get_owned_pokemon_by_name(player.active_pokemon)
    if owned is None:
        return LuckyEggUseResult(
            success=False,
            message="Нет выбранного покемона.",
        )

    if has_lucky_egg(owned.buffs):
        return LuckyEggUseResult(
            success=False,
            message=f"{LUCKY_EGG_ITEM_NAME} уже активен на {owned.name}.",
            pokemon_name=owned.name,
        )

    if not remove_inventory_item(item.item_name, 1):
        return LuckyEggUseResult(
            success=False,
            message=f"Предмет {item.item_name} закончился в рюкзаке.",
            pokemon_name=owned.name,
        )

    existing_buffs = [part.strip() for part in owned.buffs.split(",") if part.strip()]
    existing_buffs.append(LUCKY_EGG_BUFF_NAME)
    update_owned_pokemon_buffs(owned.pokemon_id, ", ".join(existing_buffs))

    return LuckyEggUseResult(
        success=True,
        message=f"{LUCKY_EGG_ITEM_NAME} применён к {owned.name}: получаемый опыт ×1.5.",
        pokemon_name=owned.name,
    )
