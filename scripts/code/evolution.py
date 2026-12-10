from __future__ import annotations

from dataclasses import dataclass

try:
    from ...database import OwnedPokemon, Pokemon, get_all_pokemon, get_owned_pokemon
except ImportError:
    from database import OwnedPokemon, Pokemon, get_all_pokemon, get_owned_pokemon

REQUIRED_FRIENDSHIP_BY_STAGE: dict[int, int] = {
    1: 10,
    2: 20,
}

STONE_ELEMENTS: dict[str, set[str]] = {
    "Fire Stone": {"Fire"},
    "Water Stone": {"Water"},
    "Thunder Stone": {"Electric"},
    "Leaf Stone": {"Grass", "Bug"},
    "Ice Stone": {"Ice"},
    "Moon Stone": {"Dark", "Fairy", "Normal", "Poison"},
    "Sun Stone": {"Grass", "Fire", "Psychic", "Dragon"},
    "Shiny Stone": {"Fairy", "Flying", "Electric", "Steel"},
    "Dusk Stone": {"Ghost", "Dark", "Poison", "Rock", "Ground"},
    "Dawn Stone": {"Psychic", "Fighting", "Ice", "Steel"},
}


@dataclass(frozen=True)
class EvolutionCandidate:
    owned_pokemon: OwnedPokemon
    current_pokemon: Pokemon
    target_pokemon: Pokemon


def required_friendship_for_evolution(current_stage: int) -> int:
    """Return the minimum friendship level required to evolve from `current_stage`."""
    return REQUIRED_FRIENDSHIP_BY_STAGE.get(current_stage, 20)


def _pokemon_elements(pokemon: Pokemon) -> set[str]:
    return {part.strip() for part in pokemon.element.split(",") if part.strip()}


def get_evolution_candidates(stone_name: str) -> list[EvolutionCandidate]:
    """Return owned Pokémon that can evolve using `stone_name`."""
    owned_list = get_owned_pokemon()
    if not owned_list:
        return []

    catalog = get_all_pokemon()
    by_id_order = sorted(catalog, key=lambda p: p.id)
    next_by_name: dict[str, Pokemon] = {}
    for idx in range(len(by_id_order) - 1):
        curr = by_id_order[idx]
        nxt = by_id_order[idx + 1]
        if nxt.stage == curr.stage + 1:
            next_by_name[curr.name] = nxt

    catalog_by_name = {p.name: p for p in catalog}
    allowed_elements = STONE_ELEMENTS.get(stone_name)

    candidates: list[EvolutionCandidate] = []
    for owned in owned_list:
        current_poke = catalog_by_name.get(owned.name)
        if current_poke is None:
            continue
        target_poke = next_by_name.get(current_poke.name)
        if target_poke is None:
            continue
        if allowed_elements is not None and not (
            _pokemon_elements(current_poke) & allowed_elements
        ):
            continue
        if owned.friendship_level < required_friendship_for_evolution(current_poke.stage):
            continue
        candidates.append(
            EvolutionCandidate(
                owned_pokemon=owned,
                current_pokemon=current_poke,
                target_pokemon=target_poke,
            )
        )

    return candidates
