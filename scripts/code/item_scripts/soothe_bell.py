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

SOOTHE_BELL_ITEM_NAME = "Soothe Bell"
SOOTHE_BELL_BUFF_PREFIX = "Soothe Bell:"
SOOTHE_BELL_FRIENDSHIP_MULTIPLIER = 1.5
SOOTHE_BELL_MAX_USES = 10


@dataclass(frozen=True)
class SootheBellUseResult:
    success: bool
    message: str
    pokemon_name: str = ""
    remaining_uses: int = 0


def get_soothe_bell_remaining(buffs: str) -> int:
    """Return remaining Soothe Bell uses from `buffs` string, or 0 if not active."""
    for part in buffs.split(","):
        token = part.strip()
        if token.startswith(SOOTHE_BELL_BUFF_PREFIX):
            raw = token[len(SOOTHE_BELL_BUFF_PREFIX) :].strip()
            try:
                return max(0, int(raw))
            except ValueError:
                return 0
    return 0


def set_soothe_bell_remaining(buffs: str, remaining: int) -> str:
    """Set or remove the Soothe Bell entry in a comma-separated `buffs` string."""
    other_buffs = [
        part.strip()
        for part in buffs.split(",")
        if part.strip() and not part.strip().startswith(SOOTHE_BELL_BUFF_PREFIX)
    ]
    if remaining > 0:
        other_buffs.append(f"{SOOTHE_BELL_BUFF_PREFIX}{remaining}")
    return ", ".join(other_buffs)


def has_soothe_bell(buffs: str) -> bool:
    """Return True if Soothe Bell is active with at least 1 use remaining."""
    return get_soothe_bell_remaining(buffs) > 0


def use_soothe_bell(item: InventoryItem) -> SootheBellUseResult:
    """Apply Soothe Bell to the active Pokémon (friendship XP ×1.5 for 10 uses)."""
    player = get_player()
    owned = get_owned_pokemon_by_name(player.active_pokemon)
    if owned is None:
        return SootheBellUseResult(
            success=False,
            message="Нет выбранного покемона.",
        )

    current_remaining = get_soothe_bell_remaining(owned.buffs)
    if current_remaining > 0:
        return SootheBellUseResult(
            success=False,
            message=(
                f"{SOOTHE_BELL_ITEM_NAME} уже активен на {owned.name} "
                f"(осталось {current_remaining} раз)."
            ),
            pokemon_name=owned.name,
            remaining_uses=current_remaining,
        )

    if not remove_inventory_item(item.item_name, 1):
        return SootheBellUseResult(
            success=False,
            message=f"Предмет {item.item_name} закончился в рюкзаке.",
            pokemon_name=owned.name,
        )

    updated_buffs = set_soothe_bell_remaining(owned.buffs, SOOTHE_BELL_MAX_USES)
    update_owned_pokemon_buffs(owned.pokemon_id, updated_buffs)

    return SootheBellUseResult(
        success=True,
        message=(
            f"{SOOTHE_BELL_ITEM_NAME} применён к {owned.name}: "
            f"опыт дружбы ×1.5 на следующие {SOOTHE_BELL_MAX_USES} применений."
        ),
        pokemon_name=owned.name,
        remaining_uses=SOOTHE_BELL_MAX_USES,
    )


def consume_soothe_bell_use(pokemon_id: int, current_buffs: str) -> str:
    """Decrement Soothe Bell counter by 1 and persist updated `buffs` to DB."""
    remaining = get_soothe_bell_remaining(current_buffs)
    if remaining <= 0:
        return current_buffs
    updated_buffs = set_soothe_bell_remaining(current_buffs, remaining - 1)
    update_owned_pokemon_buffs(pokemon_id, updated_buffs)
    return updated_buffs
