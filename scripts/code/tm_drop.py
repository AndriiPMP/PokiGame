from __future__ import annotations

import random
from dataclasses import dataclass

try:
    from ...database import (
        OwnedPokemon,
        Pokemon,
        get_all_pokemon,
        get_owned_pokemon,
        get_owned_pokemon_abilities,
    )
    from .skill_xp_progression import (
        MAX_TM_XP_GAIN,
        MIN_TM_XP_GAIN,
        max_skill_level_for_pokemon,
    )
except ImportError:
    from database import (
        OwnedPokemon,
        Pokemon,
        get_all_pokemon,
        get_owned_pokemon,
        get_owned_pokemon_abilities,
    )
    from scripts.code.skill_xp_progression import (
        MAX_TM_XP_GAIN,
        MIN_TM_XP_GAIN,
        max_skill_level_for_pokemon,
    )


@dataclass
class TmSkillDrop:
    pokemon: Pokemon
    owned_pokemon: OwnedPokemon
    ability_name: str
    element: str
    gained_xp: int


def get_tm_element(tm_name: str) -> str:
    """Extract element name from a TM item name (e.g. 'TM Fire' -> 'Fire')."""
    if tm_name.startswith("TM "):
        return tm_name[3:].strip()
    return "Normal"


def _pokemon_elements(pokemon: Pokemon) -> set[str]:
    return {part.strip() for part in pokemon.element.split(",") if part.strip()}


def _pokemon_abilities(pokemon: Pokemon) -> list[str]:
    return [part.strip() for part in pokemon.ability.split(",") if part.strip()]


def roll_tm_skill_xp(
    min_xp: int = MIN_TM_XP_GAIN,
    max_xp: int = MAX_TM_XP_GAIN,
    rng: random.Random | None = None,
) -> int:
    generator = rng or random
    return generator.randint(min_xp, max_xp)


def roll_tm_skill_drop(
    tm_name: str,
    rng: random.Random | None = None,
) -> TmSkillDrop | None:
    """Pick a random owned Pokémon and one of its available abilities for the given TM."""
    generator = rng or random
    owned_list = get_owned_pokemon()
    if not owned_list:
        return None

    catalog_by_name = {p.name: p for p in get_all_pokemon()}
    tm_element = get_tm_element(tm_name)

    candidates: list[tuple[OwnedPokemon, Pokemon, list[str]]] = []

    for owned in owned_list:
        catalog_poke = catalog_by_name.get(owned.name)
        if catalog_poke is None:
            continue
        if tm_element not in _pokemon_elements(catalog_poke):
            continue

        abilities = _pokemon_abilities(catalog_poke)
        non_base = [ab for ab in abilities if ab.lower() != "hit"]
        pool = non_base if non_base else abilities
        if not pool:
            continue

        max_skill_lvl = max_skill_level_for_pokemon(owned.level)
        existing_map = {ab.ability_name: ab for ab in get_owned_pokemon_abilities(owned.id)}
        available_pool = [
            ab for ab in pool if ab not in existing_map or existing_map[ab].level < max_skill_lvl
        ]
        if not available_pool:
            continue

        candidates.append((owned, catalog_poke, available_pool))

    if not candidates:
        return None

    owned_poke, catalog_poke, ability_pool = generator.choice(candidates)
    chosen_ability = generator.choice(ability_pool)
    gained_xp = roll_tm_skill_xp(rng=generator)

    return TmSkillDrop(
        pokemon=catalog_poke,
        owned_pokemon=owned_poke,
        ability_name=chosen_ability,
        element=tm_element,
        gained_xp=gained_xp,
    )
