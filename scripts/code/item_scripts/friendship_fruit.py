from __future__ import annotations

from dataclasses import dataclass

try:
    from ....database import (
        InventoryItem,
        OwnedPokemon,
        get_owned_pokemon,
        get_owned_pokemon_by_name,
        get_player,
        remove_inventory_item,
        update_owned_pokemon_friendship,
    )
    from .soothe_bell import (
        SOOTHE_BELL_FRIENDSHIP_MULTIPLIER,
        consume_soothe_bell_use,
        has_soothe_bell,
    )
except ImportError:
    from database import (
        InventoryItem,
        OwnedPokemon,
        get_owned_pokemon,
        get_owned_pokemon_by_name,
        get_player,
        remove_inventory_item,
        update_owned_pokemon_friendship,
    )
    from scripts.code.item_scripts.soothe_bell import (
        SOOTHE_BELL_FRIENDSHIP_MULTIPLIER,
        consume_soothe_bell_use,
        has_soothe_bell,
    )

MIN_FRIENDSHIP_LEVEL = 0
MAX_FRIENDSHIP_LEVEL = 25
FRUIT_FRIENDSHIP_XP = 50


@dataclass(frozen=True)
class FriendshipLevelUpResult:
    old_level: int
    new_level: int
    xp: int
    levels_gained: int


@dataclass(frozen=True)
class FruitUseResult:
    success: bool
    message: str
    pokemon_name: str = ""
    old_level: int = 0
    new_level: int = 0
    friendship_xp: int = 0
    gained_xp: int = 0


def friendship_xp_required_for_next_level(level: int) -> int:
    """XP needed to advance from `level` to `level + 1` (total 10,000 XP for Lv. 0 -> 25)."""
    if level >= MAX_FRIENDSHIP_LEVEL:
        return 0
    lvl = max(MIN_FRIENDSHIP_LEVEL, level)
    return 100 + lvl * 25


def apply_friendship_xp(
    level: int,
    current_xp: int,
    gained_xp: int,
) -> FriendshipLevelUpResult:
    """Add `gained_xp` to friendship progress, handling multi-level ups and max level cap."""
    old_level = max(MIN_FRIENDSHIP_LEVEL, min(MAX_FRIENDSHIP_LEVEL, level))
    if old_level >= MAX_FRIENDSHIP_LEVEL:
        return FriendshipLevelUpResult(
            old_level=MAX_FRIENDSHIP_LEVEL,
            new_level=MAX_FRIENDSHIP_LEVEL,
            xp=0,
            levels_gained=0,
        )

    new_level = old_level
    xp = max(0, current_xp) + max(0, gained_xp)

    while new_level < MAX_FRIENDSHIP_LEVEL:
        needed = friendship_xp_required_for_next_level(new_level)
        if xp < needed:
            break
        xp -= needed
        new_level += 1

    if new_level >= MAX_FRIENDSHIP_LEVEL:
        xp = 0

    return FriendshipLevelUpResult(
        old_level=old_level,
        new_level=new_level,
        xp=xp,
        levels_gained=new_level - old_level,
    )


def get_fruit_candidates() -> list[OwnedPokemon]:
    """Return owned Pokémon whose friendship level is below MAX_FRIENDSHIP_LEVEL."""
    return [op for op in get_owned_pokemon() if op.friendship_level < MAX_FRIENDSHIP_LEVEL]


def use_friendship_fruit(
    item: InventoryItem,
    target_pokemon: OwnedPokemon | None = None,
) -> FruitUseResult:
    """Use a fruit item on `target_pokemon` (or active Pokémon) to grant friendship XP."""
    owned = target_pokemon
    if owned is None:
        player = get_player()
        owned = get_owned_pokemon_by_name(player.active_pokemon)
    if owned is None:
        return FruitUseResult(
            success=False,
            message="Нет выбранного покемона.",
        )

    if owned.friendship_level >= MAX_FRIENDSHIP_LEVEL:
        return FruitUseResult(
            success=False,
            message=f"У {owned.name} уже максимальный уровень дружбы ({MAX_FRIENDSHIP_LEVEL}).",
            pokemon_name=owned.name,
            old_level=owned.friendship_level,
            new_level=owned.friendship_level,
            friendship_xp=0,
        )

    if not remove_inventory_item(item.item_name, 1):
        return FruitUseResult(
            success=False,
            message=f"Предмет {item.item_name} закончился в рюкзаке.",
            pokemon_name=owned.name,
        )

    bell_active = has_soothe_bell(owned.buffs)
    gained_xp = (
        round(FRUIT_FRIENDSHIP_XP * SOOTHE_BELL_FRIENDSHIP_MULTIPLIER)
        if bell_active
        else FRUIT_FRIENDSHIP_XP
    )
    progress = apply_friendship_xp(
        owned.friendship_level,
        owned.friendship_xp,
        gained_xp,
    )
    update_owned_pokemon_friendship(
        owned.pokemon_id,
        progress.new_level,
        progress.xp,
    )
    if bell_active:
        consume_soothe_bell_use(owned.pokemon_id, owned.buffs)

    if progress.levels_gained > 0:
        msg = (
            f"{owned.name} получил +{gained_xp} опыта дружбы! "
            f"Уровень дружбы: {progress.old_level} → {progress.new_level}."
        )
    else:
        needed = friendship_xp_required_for_next_level(progress.new_level)
        msg = (
            f"{owned.name} получил +{gained_xp} опыта дружбы "
            f"(ур. {progress.new_level}, {progress.xp}/{needed} XP)."
        )

    return FruitUseResult(
        success=True,
        message=msg,
        pokemon_name=owned.name,
        old_level=progress.old_level,
        new_level=progress.new_level,
        friendship_xp=progress.xp,
        gained_xp=gained_xp,
    )
