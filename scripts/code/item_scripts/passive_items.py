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

FOCUS_SASH_ITEM_NAME = "Focus Sash"
FOCUS_SASH_MAX_FIGHTS = 4

LEFTOVERS_ITEM_NAME = "Leftovers"
LEFTOVERS_HEAL_RATIO = 0.20
LEFTOVERS_MAX_FIGHTS = 5

CHOICE_BAND_ITEM_NAME = "Choice Band"
CHOICE_BAND_ATTACK_MULTIPLIER = 1.25
CHOICE_BAND_MAX_FIGHTS = 2

CHOICE_SCARF_ITEM_NAME = "Choice Scarf"
CHOICE_SCARF_LOOT_MULTIPLIER = 1.5
CHOICE_SCARF_MAX_FIGHTS = 3

CHOICE_SPECS_ITEM_NAME = "Choice Specs"
CHOICE_SPECS_SKILL_XP_MULTIPLIER = 1.5
CHOICE_SPECS_MAX_USES = 8

EVERSTONE_ITEM_NAME = "Everstone"
EVERSTONE_MAX_FIGHTS = 3


@dataclass(frozen=True)
class PassiveItemSpec:
    item_name: str
    duration: int
    unit: str
    effect_summary: str


PASSIVE_ITEM_SPECS: dict[str, PassiveItemSpec] = {
    FOCUS_SASH_ITEM_NAME: PassiveItemSpec(
        item_name=FOCUS_SASH_ITEM_NAME,
        duration=FOCUS_SASH_MAX_FIGHTS,
        unit="боёв",
        effect_summary="иммунитет к негативным эффектам после боя",
    ),
    LEFTOVERS_ITEM_NAME: PassiveItemSpec(
        item_name=LEFTOVERS_ITEM_NAME,
        duration=LEFTOVERS_MAX_FIGHTS,
        unit="боёв",
        effect_summary="восстановление +20% max HP после каждого боя",
    ),
    CHOICE_BAND_ITEM_NAME: PassiveItemSpec(
        item_name=CHOICE_BAND_ITEM_NAME,
        duration=CHOICE_BAND_MAX_FIGHTS,
        unit="боёв",
        effect_summary="атака ×1.25 без потери HP",
    ),
    CHOICE_SCARF_ITEM_NAME: PassiveItemSpec(
        item_name=CHOICE_SCARF_ITEM_NAME,
        duration=CHOICE_SCARF_MAX_FIGHTS,
        unit="боёв",
        effect_summary="увеличение выпадения покеболов ×1.5",
    ),
    CHOICE_SPECS_ITEM_NAME: PassiveItemSpec(
        item_name=CHOICE_SPECS_ITEM_NAME,
        duration=CHOICE_SPECS_MAX_USES,
        unit="раз",
        effect_summary="опыт навыков из TM ×1.5",
    ),
    EVERSTONE_ITEM_NAME: PassiveItemSpec(
        item_name=EVERSTONE_ITEM_NAME,
        duration=EVERSTONE_MAX_FIGHTS,
        unit="боёв",
        effect_summary="сохраняет боевые бафы (+) после боя",
    ),
}


@dataclass(frozen=True)
class PassiveItemUseResult:
    success: bool
    message: str
    pokemon_name: str = ""
    remaining: int = 0


def get_timed_buff_remaining(buffs: str, buff_name: str) -> int:
    """Return remaining charges for `buff_name:N` in `buffs`, or 0 if absent."""
    prefix = f"{buff_name}:"
    for part in buffs.split(","):
        token = part.strip()
        if token.startswith(prefix):
            raw = token[len(prefix) :].strip()
            try:
                return max(0, int(raw))
            except ValueError:
                return 0
    return 0


def set_timed_buff_remaining(buffs: str, buff_name: str, remaining: int) -> str:
    """Set or remove `buff_name:N` in a comma-separated `buffs` string."""
    prefix = f"{buff_name}:"
    other_buffs = [
        part.strip()
        for part in buffs.split(",")
        if part.strip() and not part.strip().startswith(prefix)
    ]
    if remaining > 0:
        other_buffs.append(f"{prefix}{remaining}")
    return ", ".join(other_buffs)


def has_timed_buff(buffs: str, buff_name: str) -> bool:
    return get_timed_buff_remaining(buffs, buff_name) > 0


def use_passive_item(item: InventoryItem) -> PassiveItemUseResult:
    """Apply a supported timed passive item directly to the player's active Pokémon."""
    spec = PASSIVE_ITEM_SPECS.get(item.item_name)
    if spec is None:
        return PassiveItemUseResult(
            success=False,
            message=f"Предмет {item.item_name} пока не поддерживается.",
        )

    player = get_player()
    owned = get_owned_pokemon_by_name(player.active_pokemon)
    if owned is None:
        return PassiveItemUseResult(
            success=False,
            message="Нет выбранного покемона.",
        )

    current_remaining = get_timed_buff_remaining(owned.buffs, spec.item_name)
    if current_remaining > 0:
        return PassiveItemUseResult(
            success=False,
            message=(
                f"{spec.item_name} уже активен на {owned.name} "
                f"(осталось {current_remaining} {spec.unit})."
            ),
            pokemon_name=owned.name,
            remaining=current_remaining,
        )

    if not remove_inventory_item(item.item_name, 1):
        return PassiveItemUseResult(
            success=False,
            message=f"Предмет {item.item_name} закончился в рюкзаке.",
            pokemon_name=owned.name,
        )

    updated_buffs = set_timed_buff_remaining(owned.buffs, spec.item_name, spec.duration)
    update_owned_pokemon_buffs(owned.pokemon_id, updated_buffs)

    return PassiveItemUseResult(
        success=True,
        message=(
            f"{spec.item_name} применён к {owned.name}: "
            f"{spec.effect_summary} (на {spec.duration} {spec.unit})."
        ),
        pokemon_name=owned.name,
        remaining=spec.duration,
    )
