from __future__ import annotations

from dataclasses import dataclass

try:
    from ....database import (
        InventoryItem,
        get_owned_pokemon_by_name,
        get_player,
        remove_inventory_item,
        update_owned_pokemon_buffs,
        update_owned_pokemon_hp,
    )
except ImportError:
    from database import (
        InventoryItem,
        get_owned_pokemon_by_name,
        get_player,
        remove_inventory_item,
        update_owned_pokemon_buffs,
        update_owned_pokemon_hp,
    )

SHELL_BELL_ITEM_NAME = "Shell Bell"
SHELL_BELL_BUFF_PREFIX = "Shell Bell:"
SHELL_BELL_HEAL_PER_CARD = 1
SHELL_BELL_DURATION_CARDS = 500


@dataclass(frozen=True)
class ShellBellUseResult:
    success: bool
    message: str
    pokemon_name: str = ""
    remaining_cards: int = 0


def get_shell_bell_remaining(buffs: str) -> int:
    """Return remaining Shell Bell cards from `buffs` string, or 0 if not active."""
    for part in buffs.split(","):
        token = part.strip()
        if token.startswith(SHELL_BELL_BUFF_PREFIX):
            raw = token[len(SHELL_BELL_BUFF_PREFIX) :].strip()
            try:
                return max(0, int(raw))
            except ValueError:
                return 0
    return 0


def set_shell_bell_remaining(buffs: str, remaining: int) -> str:
    """Set or remove the Shell Bell entry in a comma-separated `buffs` string."""
    other_buffs = [
        part.strip()
        for part in buffs.split(",")
        if part.strip() and not part.strip().startswith(SHELL_BELL_BUFF_PREFIX)
    ]
    if remaining > 0:
        other_buffs.append(f"{SHELL_BELL_BUFF_PREFIX}{remaining}")
    return ", ".join(other_buffs)


def use_shell_bell(item: InventoryItem) -> ShellBellUseResult:
    """Apply Shell Bell to the active Pokémon: +1 HP per correct Anki card for 500 cards."""
    player = get_player()
    owned = get_owned_pokemon_by_name(player.active_pokemon)
    if owned is None:
        return ShellBellUseResult(
            success=False,
            message="Нет выбранного покемона.",
        )

    current_remaining = get_shell_bell_remaining(owned.buffs)
    if current_remaining > 0:
        return ShellBellUseResult(
            success=False,
            message=(
                f"{SHELL_BELL_ITEM_NAME} уже активен на {owned.name} "
                f"(осталось {current_remaining} карт)."
            ),
            pokemon_name=owned.name,
            remaining_cards=current_remaining,
        )

    if not remove_inventory_item(item.item_name, 1):
        return ShellBellUseResult(
            success=False,
            message=f"Предмет {item.item_name} закончился в рюкзаке.",
            pokemon_name=owned.name,
        )

    updated_buffs = set_shell_bell_remaining(owned.buffs, SHELL_BELL_DURATION_CARDS)
    update_owned_pokemon_buffs(owned.pokemon_id, updated_buffs)

    return ShellBellUseResult(
        success=True,
        message=(
            f"{SHELL_BELL_ITEM_NAME} применён к {owned.name}: "
            f"+{SHELL_BELL_HEAL_PER_CARD} HP за каждый правильный ответ "
            f"(на {SHELL_BELL_DURATION_CARDS} карт)."
        ),
        pokemon_name=owned.name,
        remaining_cards=SHELL_BELL_DURATION_CARDS,
    )


def consume_shell_bell_card() -> bool:
    """Heal active Pokémon by +1 HP and decrement Shell Bell counter on a correct answer."""
    player = get_player()
    owned = get_owned_pokemon_by_name(player.active_pokemon)
    if owned is None:
        return False

    remaining = get_shell_bell_remaining(owned.buffs)
    if remaining <= 0:
        return False

    if owned.hp < owned.max_hp:
        new_hp = min(owned.max_hp, owned.hp + SHELL_BELL_HEAL_PER_CARD)
        update_owned_pokemon_hp(owned.pokemon_id, new_hp)

    updated_buffs = set_shell_bell_remaining(owned.buffs, remaining - 1)
    update_owned_pokemon_buffs(owned.pokemon_id, updated_buffs)
    return True
