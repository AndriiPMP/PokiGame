from __future__ import annotations

from dataclasses import dataclass

from .xp_progression import MAX_LEVEL, MIN_LEVEL


@dataclass(frozen=True)
class RarityHpConfig:
    base_hp: int
    growth_factor: float


RARITY_HP_CONFIG: dict[str, RarityHpConfig] = {
    "Common": RarityHpConfig(base_hp=20, growth_factor=0.08),
    "Starter": RarityHpConfig(base_hp=26, growth_factor=0.09),
    "Pseudo-Legendary": RarityHpConfig(base_hp=35, growth_factor=0.10),
    "Ultra Beast": RarityHpConfig(base_hp=42, growth_factor=0.11),
    "Legendary": RarityHpConfig(base_hp=50, growth_factor=0.12),
    "Mythical": RarityHpConfig(base_hp=60, growth_factor=0.13),
}

DEFAULT_HP_CONFIG = RARITY_HP_CONFIG["Common"]
GROWTH_EXPONENT = 1.15


def get_base_hp(rarity: str = "Common") -> int:
    """Return starting max HP at level 1 for the given Pokémon rarity."""
    config = RARITY_HP_CONFIG.get(rarity, DEFAULT_HP_CONFIG)
    return config.base_hp


def calculate_max_hp(level: int, rarity: str = "Common") -> int:
    """Calculate max HP for `level` (1..99) and `rarity` with superlinear growth."""
    config = RARITY_HP_CONFIG.get(rarity, DEFAULT_HP_CONFIG)
    clamped_level = min(MAX_LEVEL, max(MIN_LEVEL, level))
    if clamped_level == MIN_LEVEL:
        return config.base_hp
    offset = clamped_level - 1
    multiplier = 1.0 + config.growth_factor * (offset**GROWTH_EXPONENT)
    return round(config.base_hp * multiplier)


def scale_hp_on_level_up(
    current_hp: int,
    old_max_hp: int,
    new_level: int,
    rarity: str = "Common",
) -> tuple[int, int]:
    """Return `(new_hp, new_max_hp)` after leveling up, adding the max HP increase."""
    new_max_hp = calculate_max_hp(new_level, rarity)
    hp_gain = max(0, new_max_hp - max(1, old_max_hp))
    new_hp = min(new_max_hp, max(0, current_hp) + hp_gain)
    return new_hp, new_max_hp
