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

AMULET_COIN_ITEM_NAME = "Amulet Coin"
AMULET_COIN_BUFF_PREFIX = "Amulet Coin:"
AMULET_COIN_MULTIPLIER = 2
AMULET_COIN_DURATION_CARDS = 500


@dataclass(frozen=True)
class AmuletCoinUseResult:
    success: bool
    message: str
    pokemon_name: str = ""
    remaining_cards: int = 0


def get_amulet_coin_remaining(buffs: str) -> int:
    """Return remaining Amulet Coin cards from `buffs` string, or 0 if not active."""
    for part in buffs.split(","):
        token = part.strip()
        if token.startswith(AMULET_COIN_BUFF_PREFIX):
            raw = token[len(AMULET_COIN_BUFF_PREFIX) :].strip()
            try:
                return max(0, int(raw))
            except ValueError:
                return 0
    return 0


def set_amulet_coin_remaining(buffs: str, remaining: int) -> str:
    """Set or remove the Amulet Coin entry in a comma-separated `buffs` string."""
    other_buffs = [
        part.strip()
        for part in buffs.split(",")
        if part.strip() and not part.strip().startswith(AMULET_COIN_BUFF_PREFIX)
    ]
    if remaining > 0:
        other_buffs.append(f"{AMULET_COIN_BUFF_PREFIX}{remaining}")
    return ", ".join(other_buffs)


def use_amulet_coin(item: InventoryItem) -> AmuletCoinUseResult:
    """Apply Amulet Coin directly to the player's active Pokémon for 500 Anki cards."""
    player = get_player()
    owned = get_owned_pokemon_by_name(player.active_pokemon)
    if owned is None:
        return AmuletCoinUseResult(
            success=False,
            message="Нет выбранного покемона.",
        )

    current_remaining = get_amulet_coin_remaining(owned.buffs)
    if current_remaining > 0:
        return AmuletCoinUseResult(
            success=False,
            message=(
                f"{AMULET_COIN_ITEM_NAME} уже активен на {owned.name} "
                f"(осталось {current_remaining} карт)."
            ),
            pokemon_name=owned.name,
            remaining_cards=current_remaining,
        )

    if not remove_inventory_item(item.item_name, 1):
        return AmuletCoinUseResult(
            success=False,
            message=f"Предмет {item.item_name} закончился в рюкзаке.",
            pokemon_name=owned.name,
        )

    updated_buffs = set_amulet_coin_remaining(owned.buffs, AMULET_COIN_DURATION_CARDS)
    update_owned_pokemon_buffs(owned.pokemon_id, updated_buffs)

    return AmuletCoinUseResult(
        success=True,
        message=(
            f"{AMULET_COIN_ITEM_NAME} применён к {owned.name}: "
            f"монеты ×{AMULET_COIN_MULTIPLIER} на следующие {AMULET_COIN_DURATION_CARDS} карт."
        ),
        pokemon_name=owned.name,
        remaining_cards=AMULET_COIN_DURATION_CARDS,
    )


def consume_amulet_coin_card() -> int:
    """Decrement active Pokémon's Amulet Coin counter by 1 card; return coin multiplier (1 or 2)."""
    player = get_player()
    owned = get_owned_pokemon_by_name(player.active_pokemon)
    if owned is None:
        return 1

    remaining = get_amulet_coin_remaining(owned.buffs)
    if remaining <= 0:
        return 1

    new_remaining = remaining - 1
    updated_buffs = set_amulet_coin_remaining(owned.buffs, new_remaining)
    update_owned_pokemon_buffs(owned.pokemon_id, updated_buffs)
    return AMULET_COIN_MULTIPLIER
