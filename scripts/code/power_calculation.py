from __future__ import annotations

from dataclasses import dataclass

try:
    from .hp_progression import calculate_max_hp, get_evolution_stage_multiplier
    from .item_scripts.life_orb import LIFE_ORB_ATTACK_MULTIPLIER, has_life_orb
    from .item_scripts.passive_items import (
        CHOICE_BAND_ATTACK_MULTIPLIER,
        CHOICE_BAND_ITEM_NAME,
        has_timed_buff,
    )
    from .skill_xp_progression import MAX_SKILL_TOTAL_XP
    from .xp_progression import MAX_LEVEL
except ImportError:
    from scripts.code.hp_progression import calculate_max_hp, get_evolution_stage_multiplier
    from scripts.code.item_scripts.life_orb import LIFE_ORB_ATTACK_MULTIPLIER, has_life_orb
    from scripts.code.item_scripts.passive_items import (
        CHOICE_BAND_ATTACK_MULTIPLIER,
        CHOICE_BAND_ITEM_NAME,
        has_timed_buff,
    )
    from scripts.code.skill_xp_progression import MAX_SKILL_TOTAL_XP
    from scripts.code.xp_progression import MAX_LEVEL

MAX_ACTIVE_SKILLS = 4
SKILL_COUNT_BONUS = 0.15
SKILL_XP_MAX_BONUS = 0.72
BUFF_POWER_MULTIPLIER = 1.15


def count_buffs(buffs: str | list[str] | tuple[str, ...] | int = "") -> int:
    """Count active positive combat buffs (entries starting with '+')."""
    if isinstance(buffs, int):
        return max(0, buffs)
    parts = (
        [part.strip() for part in buffs.split(",")]
        if isinstance(buffs, str)
        else [str(part).strip() for part in buffs]
    )
    return len([part for part in parts if part.startswith("+")])


@dataclass(frozen=True)
class PokemonPowerBreakdown:
    power: int
    max_hp: int
    skill_count: int
    avg_skill_xp: float
    count_multiplier: float
    xp_multiplier: float
    stage_multiplier: float = 1.0
    buff_count: int = 0
    buff_multiplier: float = 1.0


def calculate_pokemon_power_breakdown(
    max_hp: int,
    skill_xps: list[int],
    stage: int = 1,
    buffs: str | list[str] | tuple[str, ...] | int = "",
) -> PokemonPowerBreakdown:
    """Calculate Pokémon combat power from max HP, skills' XP, evolution stage, and buffs."""
    safe_hp = max(1, max_hp)
    clamped_xps = [min(MAX_SKILL_TOTAL_XP, max(0, xp)) for xp in skill_xps[:MAX_ACTIVE_SKILLS]]
    if not clamped_xps:
        clamped_xps = [0]

    skill_count = len(clamped_xps)
    avg_xp = sum(clamped_xps) / skill_count

    count_multiplier = 1.0 + SKILL_COUNT_BONUS * (skill_count - 1)
    xp_ratio = avg_xp / max(1, MAX_SKILL_TOTAL_XP)
    xp_multiplier = 1.0 + SKILL_XP_MAX_BONUS * xp_ratio
    stage_multiplier = get_evolution_stage_multiplier(stage)
    buff_count = count_buffs(buffs)
    buff_multiplier = BUFF_POWER_MULTIPLIER**buff_count
    if isinstance(buffs, str) and has_life_orb(buffs):
        buff_multiplier *= LIFE_ORB_ATTACK_MULTIPLIER
    if isinstance(buffs, str) and has_timed_buff(buffs, CHOICE_BAND_ITEM_NAME):
        buff_multiplier *= CHOICE_BAND_ATTACK_MULTIPLIER
    power = max(
        1,
        round(safe_hp * count_multiplier * xp_multiplier * stage_multiplier * buff_multiplier),
    )

    return PokemonPowerBreakdown(
        power=power,
        max_hp=safe_hp,
        skill_count=skill_count,
        avg_skill_xp=round(avg_xp, 2),
        count_multiplier=round(count_multiplier, 3),
        xp_multiplier=round(xp_multiplier, 3),
        stage_multiplier=round(stage_multiplier, 3),
        buff_count=buff_count,
        buff_multiplier=round(buff_multiplier, 3),
    )


def calculate_pokemon_power(
    max_hp: int,
    skill_xps: list[int],
    stage: int = 1,
    buffs: str | list[str] | tuple[str, ...] | int = "",
) -> int:
    """Return a single integer power score for a Pokémon."""
    return calculate_pokemon_power_breakdown(max_hp, skill_xps, stage=stage, buffs=buffs).power


def calculate_pokemon_power_by_rarity(
    rarity: str,
    level: int,
    skill_xps: list[int],
    stage: int = 1,
    buffs: str | list[str] | tuple[str, ...] | int = "",
) -> int:
    """Calculate Pokémon power using rarity, level, skills' XP, evolution stage, and buffs."""
    max_hp = calculate_max_hp(level, rarity, stage=stage)
    return calculate_pokemon_power(max_hp, skill_xps, stage=stage, buffs=buffs)


def calculate_max_pokemon_power(
    rarity: str,
    total_abilities_count: int = MAX_ACTIVE_SKILLS,
    stage: int = 1,
    buffs: str | list[str] | tuple[str, ...] | int = "",
) -> int:
    """Calculate maximum achievable power for a Pokémon at MAX_LEVEL with maxed skill XP."""
    max_skills = min(MAX_ACTIVE_SKILLS, max(1, total_abilities_count))
    max_skill_xps = [MAX_SKILL_TOTAL_XP] * max_skills
    return calculate_pokemon_power_by_rarity(
        rarity,
        MAX_LEVEL,
        max_skill_xps,
        stage=stage,
        buffs=buffs,
    )
