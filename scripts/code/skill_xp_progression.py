from __future__ import annotations

from dataclasses import dataclass

SKILL_MIN_LEVEL = 1
SKILL_MAX_LEVEL = 10
MIN_TM_XP_GAIN = 5
MAX_TM_XP_GAIN = 15


@dataclass
class SkillLevelUpResult:
    old_level: int
    new_level: int
    xp: int
    xp_to_next: int
    levels_gained: int
    reached_max_level: bool


def skill_xp_required_for_next_level(level: int) -> int:
    """Return XP needed to advance a skill from `level` to `level + 1` (0 at max level)."""
    if level >= SKILL_MAX_LEVEL:
        return 0
    clamped = max(SKILL_MIN_LEVEL, level)
    offset = clamped - 1
    return round(20 + 12.5 * offset + 2.5 * (offset**2))


def apply_skill_xp(level: int, current_xp: int, gained_xp: int) -> SkillLevelUpResult:
    """Add `gained_xp` to a skill and return its updated level and leftover XP."""
    start_level = min(SKILL_MAX_LEVEL, max(SKILL_MIN_LEVEL, level))
    if start_level >= SKILL_MAX_LEVEL:
        return SkillLevelUpResult(
            old_level=SKILL_MAX_LEVEL,
            new_level=SKILL_MAX_LEVEL,
            xp=0,
            xp_to_next=0,
            levels_gained=0,
            reached_max_level=True,
        )

    new_level = start_level
    xp = max(0, current_xp) + max(0, gained_xp)

    while new_level < SKILL_MAX_LEVEL:
        needed = skill_xp_required_for_next_level(new_level)
        if xp < needed:
            break
        xp -= needed
        new_level += 1

    if new_level >= SKILL_MAX_LEVEL:
        xp = 0
        xp_to_next = 0
    else:
        xp_to_next = skill_xp_required_for_next_level(new_level)

    return SkillLevelUpResult(
        old_level=start_level,
        new_level=new_level,
        xp=xp,
        xp_to_next=xp_to_next,
        levels_gained=new_level - start_level,
        reached_max_level=new_level >= SKILL_MAX_LEVEL,
    )


def skill_xp_progress_ratio(level: int, current_xp: int) -> float:
    """Return progress toward next skill level in [0.0, 1.0] (1.0 at max level)."""
    if level >= SKILL_MAX_LEVEL:
        return 1.0
    needed = skill_xp_required_for_next_level(level)
    if needed <= 0:
        return 1.0
    return min(1.0, max(0.0, current_xp / needed))
