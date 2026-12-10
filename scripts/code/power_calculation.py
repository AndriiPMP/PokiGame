from __future__ import annotations

from dataclasses import dataclass

try:
    from .hp_progression import calculate_max_hp
    from .skill_xp_progression import SKILL_MAX_LEVEL, SKILL_MIN_LEVEL
    from .xp_progression import MAX_LEVEL
except ImportError:
    from scripts.code.hp_progression import calculate_max_hp
    from scripts.code.skill_xp_progression import SKILL_MAX_LEVEL, SKILL_MIN_LEVEL
    from scripts.code.xp_progression import MAX_LEVEL

MAX_ACTIVE_SKILLS = 4
SKILL_COUNT_BONUS = 0.15
SKILL_LEVEL_BONUS = 0.08


@dataclass(frozen=True)
class PokemonPowerBreakdown:
    power: int
    max_hp: int
    skill_count: int
    avg_skill_level: float
    count_multiplier: float
    level_multiplier: float


def calculate_pokemon_power_breakdown(
    max_hp: int,
    skill_levels: list[int],
) -> PokemonPowerBreakdown:
    """Calculate Pokémon combat power from its max HP and selected skills' levels."""
    safe_hp = max(1, max_hp)
    clamped_levels = [
        min(SKILL_MAX_LEVEL, max(SKILL_MIN_LEVEL, lvl)) for lvl in skill_levels[:MAX_ACTIVE_SKILLS]
    ]
    if not clamped_levels:
        clamped_levels = [SKILL_MIN_LEVEL]

    skill_count = len(clamped_levels)
    avg_level = sum(clamped_levels) / skill_count

    count_multiplier = 1.0 + SKILL_COUNT_BONUS * (skill_count - 1)
    level_multiplier = 1.0 + SKILL_LEVEL_BONUS * (avg_level - 1.0)
    power = max(1, round(safe_hp * count_multiplier * level_multiplier))

    return PokemonPowerBreakdown(
        power=power,
        max_hp=safe_hp,
        skill_count=skill_count,
        avg_skill_level=round(avg_level, 2),
        count_multiplier=round(count_multiplier, 3),
        level_multiplier=round(level_multiplier, 3),
    )


def calculate_pokemon_power(max_hp: int, skill_levels: list[int]) -> int:
    """Return a single integer power score for a Pokémon."""
    return calculate_pokemon_power_breakdown(max_hp, skill_levels).power


def calculate_pokemon_power_by_rarity(
    rarity: str,
    level: int,
    skill_levels: list[int],
) -> int:
    """Calculate Pokémon power using its rarity, level, and selected skills' levels."""
    max_hp = calculate_max_hp(level, rarity)
    return calculate_pokemon_power(max_hp, skill_levels)


def calculate_max_pokemon_power(
    rarity: str,
    total_abilities_count: int = MAX_ACTIVE_SKILLS,
) -> int:
    """Calculate maximum achievable power for a Pokémon at MAX_LEVEL with maxed skills."""
    max_skills = min(MAX_ACTIVE_SKILLS, max(1, total_abilities_count))
    max_skill_levels = [SKILL_MAX_LEVEL] * max_skills
    return calculate_pokemon_power_by_rarity(rarity, MAX_LEVEL, max_skill_levels)
