from __future__ import annotations

from dataclasses import dataclass

try:
    from .hp_progression import calculate_max_hp
    from .skill_xp_progression import MAX_SKILL_TOTAL_XP
    from .xp_progression import MAX_LEVEL
except ImportError:
    from scripts.code.hp_progression import calculate_max_hp
    from scripts.code.skill_xp_progression import MAX_SKILL_TOTAL_XP
    from scripts.code.xp_progression import MAX_LEVEL

MAX_ACTIVE_SKILLS = 4
SKILL_COUNT_BONUS = 0.15
SKILL_XP_MAX_BONUS = 0.72


@dataclass(frozen=True)
class PokemonPowerBreakdown:
    power: int
    max_hp: int
    skill_count: int
    avg_skill_xp: float
    count_multiplier: float
    xp_multiplier: float


def calculate_pokemon_power_breakdown(
    max_hp: int,
    skill_xps: list[int],
) -> PokemonPowerBreakdown:
    """Calculate Pokémon combat power from its max HP and selected skills' total XP."""
    safe_hp = max(1, max_hp)
    clamped_xps = [min(MAX_SKILL_TOTAL_XP, max(0, xp)) for xp in skill_xps[:MAX_ACTIVE_SKILLS]]
    if not clamped_xps:
        clamped_xps = [0]

    skill_count = len(clamped_xps)
    avg_xp = sum(clamped_xps) / skill_count

    count_multiplier = 1.0 + SKILL_COUNT_BONUS * (skill_count - 1)
    xp_ratio = avg_xp / max(1, MAX_SKILL_TOTAL_XP)
    xp_multiplier = 1.0 + SKILL_XP_MAX_BONUS * xp_ratio
    power = max(1, round(safe_hp * count_multiplier * xp_multiplier))

    return PokemonPowerBreakdown(
        power=power,
        max_hp=safe_hp,
        skill_count=skill_count,
        avg_skill_xp=round(avg_xp, 2),
        count_multiplier=round(count_multiplier, 3),
        xp_multiplier=round(xp_multiplier, 3),
    )


def calculate_pokemon_power(max_hp: int, skill_xps: list[int]) -> int:
    """Return a single integer power score for a Pokémon."""
    return calculate_pokemon_power_breakdown(max_hp, skill_xps).power


def calculate_pokemon_power_by_rarity(
    rarity: str,
    level: int,
    skill_xps: list[int],
) -> int:
    """Calculate Pokémon power using its rarity, level, and selected skills' total XP."""
    max_hp = calculate_max_hp(level, rarity)
    return calculate_pokemon_power(max_hp, skill_xps)


def calculate_max_pokemon_power(
    rarity: str,
    total_abilities_count: int = MAX_ACTIVE_SKILLS,
) -> int:
    """Calculate maximum achievable power for a Pokémon at MAX_LEVEL with maxed skill XP."""
    max_skills = min(MAX_ACTIVE_SKILLS, max(1, total_abilities_count))
    max_skill_xps = [MAX_SKILL_TOTAL_XP] * max_skills
    return calculate_pokemon_power_by_rarity(rarity, MAX_LEVEL, max_skill_xps)
