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

QUICK_CLAW_ITEM_NAME = "Quick Claw"
QUICK_CLAW_BUFF_PREFIX = "Quick Claw:"
QUICK_CLAW_DODGE_CHANCE = 0.50
QUICK_CLAW_MAX_FIGHTS = 3


@dataclass(frozen=True)
class QuickClawUseResult:
    success: bool
    message: str
    pokemon_name: str = ""
    remaining_fights: int = 0


def get_quick_claw_remaining(buffs: str) -> int:
    """Return remaining Quick Claw fights from `buffs` string, or 0 if not active."""
    for part in buffs.split(","):
        token = part.strip()
        if token.startswith(QUICK_CLAW_BUFF_PREFIX):
            raw = token[len(QUICK_CLAW_BUFF_PREFIX) :].strip()
            try:
                return max(0, int(raw))
            except ValueError:
                return 0
    return 0


def set_quick_claw_remaining(buffs: str, remaining: int) -> str:
    """Set or remove the Quick Claw entry in a comma-separated `buffs` string."""
    other_buffs = [
        part.strip()
        for part in buffs.split(",")
        if part.strip() and not part.strip().startswith(QUICK_CLAW_BUFF_PREFIX)
    ]
    if remaining > 0:
        other_buffs.append(f"{QUICK_CLAW_BUFF_PREFIX}{remaining}")
    return ", ".join(other_buffs)


def has_quick_claw(buffs: str) -> bool:
    """Return True if Quick Claw is active with at least 1 fight remaining."""
    return get_quick_claw_remaining(buffs) > 0


def use_quick_claw(item: InventoryItem) -> QuickClawUseResult:
    """Apply Quick Claw to the active Pokémon: 50% chance to avoid HP loss for 3 fights."""
    player = get_player()
    owned = get_owned_pokemon_by_name(player.active_pokemon)
    if owned is None:
        return QuickClawUseResult(
            success=False,
            message="Нет выбранного покемона.",
        )

    current_remaining = get_quick_claw_remaining(owned.buffs)
    if current_remaining > 0:
        return QuickClawUseResult(
            success=False,
            message=(
                f"{QUICK_CLAW_ITEM_NAME} уже активен на {owned.name} "
                f"(осталось {current_remaining} боёв)."
            ),
            pokemon_name=owned.name,
            remaining_fights=current_remaining,
        )

    if not remove_inventory_item(item.item_name, 1):
        return QuickClawUseResult(
            success=False,
            message=f"Предмет {item.item_name} закончился в рюкзаке.",
            pokemon_name=owned.name,
        )

    updated_buffs = set_quick_claw_remaining(owned.buffs, QUICK_CLAW_MAX_FIGHTS)
    update_owned_pokemon_buffs(owned.pokemon_id, updated_buffs)

    return QuickClawUseResult(
        success=True,
        message=(
            f"{QUICK_CLAW_ITEM_NAME} применён к {owned.name}: "
            f"шанс 50% не потерять HP в бою (на {QUICK_CLAW_MAX_FIGHTS} боя)."
        ),
        pokemon_name=owned.name,
        remaining_fights=QUICK_CLAW_MAX_FIGHTS,
    )
