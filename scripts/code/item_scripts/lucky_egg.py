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
LUCKY_EGG_BUFF_PREFIX = "Lucky Egg:"
LUCKY_EGG_XP_MULTIPLIER = 1.5
LUCKY_EGG_MAX_USES = 10


@dataclass(frozen=True)
class LuckyEggUseResult:
    success: bool
    message: str
    pokemon_name: str = ""
    remaining_uses: int = 0


def get_lucky_egg_remaining(buffs: str) -> int:
    """Return remaining Lucky Egg uses from `buffs` string, or 0 if not active."""
    for part in buffs.split(","):
        token = part.strip()
        if token.startswith(LUCKY_EGG_BUFF_PREFIX):
            raw = token[len(LUCKY_EGG_BUFF_PREFIX) :].strip()
            try:
                return max(0, int(raw))
            except ValueError:
                return 0
    return 0


def set_lucky_egg_remaining(buffs: str, remaining: int) -> str:
    """Set or remove the Lucky Egg entry in a comma-separated `buffs` string."""
    other_buffs = [
        part.strip()
        for part in buffs.split(",")
        if part.strip()
        and part.strip() != LUCKY_EGG_BUFF_NAME
        and not part.strip().startswith(LUCKY_EGG_BUFF_PREFIX)
    ]
    if remaining > 0:
        other_buffs.append(f"{LUCKY_EGG_BUFF_PREFIX}{remaining}")
    return ", ".join(other_buffs)


def has_lucky_egg(buffs: str) -> bool:
    """Return True if Lucky Egg is active with at least 1 use remaining."""
    return get_lucky_egg_remaining(buffs) > 0


def use_lucky_egg(item: InventoryItem) -> LuckyEggUseResult:
    """Apply Lucky Egg directly to the player's active Pokémon (XP ×1.5 for 10 drops)."""
    player = get_player()
    owned = get_owned_pokemon_by_name(player.active_pokemon)
    if owned is None:
        return LuckyEggUseResult(
            success=False,
            message="Нет выбранного покемона.",
        )

    current_remaining = get_lucky_egg_remaining(owned.buffs)
    if current_remaining > 0:
        return LuckyEggUseResult(
            success=False,
            message=(
                f"{LUCKY_EGG_ITEM_NAME} уже активен на {owned.name} "
                f"(осталось {current_remaining} раз)."
            ),
            pokemon_name=owned.name,
            remaining_uses=current_remaining,
        )

    if not remove_inventory_item(item.item_name, 1):
        return LuckyEggUseResult(
            success=False,
            message=f"Предмет {item.item_name} закончился в рюкзаке.",
            pokemon_name=owned.name,
        )

    updated_buffs = set_lucky_egg_remaining(owned.buffs, LUCKY_EGG_MAX_USES)
    update_owned_pokemon_buffs(owned.pokemon_id, updated_buffs)

    return LuckyEggUseResult(
        success=True,
        message=(
            f"{LUCKY_EGG_ITEM_NAME} применён к {owned.name}: "
            f"получаемый опыт ×1.5 (на {LUCKY_EGG_MAX_USES} выпадений)."
        ),
        pokemon_name=owned.name,
        remaining_uses=LUCKY_EGG_MAX_USES,
    )


def consume_lucky_egg_use(pokemon_id: int, current_buffs: str) -> str:
    """Decrement Lucky Egg counter by 1 on a Pokéball drop and persist to DB."""
    remaining = get_lucky_egg_remaining(current_buffs)
    if remaining <= 0:
        return current_buffs
    updated_buffs = set_lucky_egg_remaining(current_buffs, remaining - 1)
    update_owned_pokemon_buffs(pokemon_id, updated_buffs)
    return updated_buffs
