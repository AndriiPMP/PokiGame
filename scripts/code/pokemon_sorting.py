from __future__ import annotations

try:
    from ...database import (
        OwnedPokemon,
        get_all_pokemon,
        get_owned_pokemon_abilities,
        get_player,
    )
    from .power_calculation import MAX_ACTIVE_SKILLS, calculate_pokemon_power
    from .skill_xp_progression import skill_total_xp
except ImportError:
    from database import (
        OwnedPokemon,
        get_all_pokemon,
        get_owned_pokemon_abilities,
        get_player,
    )
    from scripts.code.power_calculation import MAX_ACTIVE_SKILLS, calculate_pokemon_power
    from scripts.code.skill_xp_progression import skill_total_xp

SORT_BY_ATTACK = "attack"
SORT_BY_HP = "hp"
SORT_BY_RARITY = "rarity"
SORT_BY_LEVEL = "level"

POKEMON_SORT_OPTIONS: tuple[tuple[str, str], ...] = (
    (SORT_BY_ATTACK, "По силе атаки"),
    (SORT_BY_HP, "По здоровью"),
    (SORT_BY_RARITY, "По категории"),
    (SORT_BY_LEVEL, "По уровню"),
)

RARITY_RANK: dict[str, int] = {
    "Common": 0,
    "Starter": 1,
    "Pseudo-Legendary": 2,
    "Ultra Beast": 3,
    "Legendary": 4,
    "Mythical": 5,
}


def _resolve_active_name(active_pokemon_name: str | None) -> str:
    if active_pokemon_name is not None:
        return active_pokemon_name
    return get_player().active_pokemon


def _active_priority(owned: OwnedPokemon, active_name: str) -> int:
    return 0 if owned.name == active_name else 1


def _compute_attack(owned: OwnedPokemon, stage: int) -> int:
    ability_stats = {ab.ability_name: ab for ab in get_owned_pokemon_abilities(owned.id)}
    owned_abilities = [a.strip() for a in owned.ability.split(",") if a.strip()][:MAX_ACTIVE_SKILLS]
    skill_xps = [
        skill_total_xp(ability_stats[ab].level, ability_stats[ab].xp) if ab in ability_stats else 0
        for ab in owned_abilities
    ]
    return calculate_pokemon_power(owned.max_hp, skill_xps, stage=stage, buffs=owned.buffs)


def sort_owned_by_attack(
    owned_list: list[OwnedPokemon],
    active_pokemon_name: str | None = None,
) -> list[OwnedPokemon]:
    """Sort owned Pokémon by current attack power descending (active Pokémon first)."""
    active_name = _resolve_active_name(active_pokemon_name)
    stage_by_name = {p.name: p.stage for p in get_all_pokemon()}
    attack_cache = {op.id: _compute_attack(op, stage_by_name.get(op.name, 1)) for op in owned_list}
    return sorted(
        owned_list,
        key=lambda op: (_active_priority(op, active_name), -attack_cache[op.id], op.name),
    )


def sort_owned_by_hp(
    owned_list: list[OwnedPokemon],
    active_pokemon_name: str | None = None,
) -> list[OwnedPokemon]:
    """Sort owned Pokémon by max HP descending (active Pokémon first)."""
    active_name = _resolve_active_name(active_pokemon_name)
    return sorted(
        owned_list,
        key=lambda op: (_active_priority(op, active_name), -op.max_hp, -op.hp, op.name),
    )


def sort_owned_by_rarity(
    owned_list: list[OwnedPokemon],
    active_pokemon_name: str | None = None,
) -> list[OwnedPokemon]:
    """Sort owned Pokémon from highest rarity (Mythical) to Common (active Pokémon first)."""
    active_name = _resolve_active_name(active_pokemon_name)
    rarity_by_name = {p.name: p.rarity for p in get_all_pokemon()}
    return sorted(
        owned_list,
        key=lambda op: (
            _active_priority(op, active_name),
            -RARITY_RANK.get(rarity_by_name.get(op.name, "Common"), 0),
            -op.level,
            op.name,
        ),
    )


def sort_owned_by_level(
    owned_list: list[OwnedPokemon],
    active_pokemon_name: str | None = None,
) -> list[OwnedPokemon]:
    """Sort owned Pokémon by level descending (active Pokémon first)."""
    active_name = _resolve_active_name(active_pokemon_name)
    return sorted(
        owned_list,
        key=lambda op: (_active_priority(op, active_name), -op.level, -op.xp, op.name),
    )


def sort_owned_pokemon(
    owned_list: list[OwnedPokemon],
    sort_mode: str = SORT_BY_ATTACK,
    active_pokemon_name: str | None = None,
) -> list[OwnedPokemon]:
    """Sort owned Pokémon according to `sort_mode`, always placing active Pokémon first."""
    match sort_mode:
        case "hp":
            return sort_owned_by_hp(owned_list, active_pokemon_name)
        case "rarity":
            return sort_owned_by_rarity(owned_list, active_pokemon_name)
        case "level":
            return sort_owned_by_level(owned_list, active_pokemon_name)
        case _:
            return sort_owned_by_attack(owned_list, active_pokemon_name)
