from __future__ import annotations

from dataclasses import dataclass

MIN_LEVEL = 1
MAX_LEVEL = 99


@dataclass
class LevelUpResult:
    old_level: int
    new_level: int
    xp: int
    xp_to_next: int
    levels_gained: int
    reached_max_level: bool


def xp_required_for_next_level(level: int) -> int:
    """Return XP needed to advance from `level` to `level + 1` (0 at MAX_LEVEL)."""
    if level >= MAX_LEVEL:
        return 0
    clamped = max(MIN_LEVEL, level)
    offset = clamped - 1
    return round(20 + 22 * offset + 0.8 * (offset**2))


def apply_xp(
    level: int,
    current_xp: int,
    gained_xp: int,
    buffs: str = "",
) -> LevelUpResult:
    """Add `gained_xp` to a Pokémon (×1.5 integer if Lucky Egg is active) and return progress."""
    start_level = min(MAX_LEVEL, max(MIN_LEVEL, level))
    if start_level >= MAX_LEVEL:
        return LevelUpResult(
            old_level=MAX_LEVEL,
            new_level=MAX_LEVEL,
            xp=0,
            xp_to_next=0,
            levels_gained=0,
            reached_max_level=True,
        )

    effective_xp = max(0, gained_xp)
    if buffs:
        try:
            from .item_scripts.lucky_egg import LUCKY_EGG_XP_MULTIPLIER, has_lucky_egg
        except ImportError:
            from scripts.code.item_scripts.lucky_egg import LUCKY_EGG_XP_MULTIPLIER, has_lucky_egg

        if has_lucky_egg(buffs):
            effective_xp = round(effective_xp * LUCKY_EGG_XP_MULTIPLIER)

    new_level = start_level
    xp = max(0, current_xp) + effective_xp

    while new_level < MAX_LEVEL:
        needed = xp_required_for_next_level(new_level)
        if xp < needed:
            break
        xp -= needed
        new_level += 1

    if new_level >= MAX_LEVEL:
        xp = 0
        xp_to_next = 0
    else:
        xp_to_next = xp_required_for_next_level(new_level)

    return LevelUpResult(
        old_level=start_level,
        new_level=new_level,
        xp=xp,
        xp_to_next=xp_to_next,
        levels_gained=new_level - start_level,
        reached_max_level=new_level >= MAX_LEVEL,
    )


def xp_progress_ratio(level: int, current_xp: int) -> float:
    """Return progress toward next level in [0.0, 1.0] (1.0 at MAX_LEVEL)."""
    if level >= MAX_LEVEL:
        return 1.0
    needed = xp_required_for_next_level(level)
    if needed <= 0:
        return 1.0
    return min(1.0, max(0.0, current_xp / needed))
