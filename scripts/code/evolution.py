from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

try:
    from ...database import (
        InventoryItem,
        OwnedPokemon,
        Pokemon,
        evolve_owned_pokemon,
        get_all_pokemon,
        get_owned_pokemon,
        has_pokemon,
        remove_inventory_item,
    )
except ImportError:
    from database import (
        InventoryItem,
        OwnedPokemon,
        Pokemon,
        evolve_owned_pokemon,
        get_all_pokemon,
        get_owned_pokemon,
        has_pokemon,
        remove_inventory_item,
    )

EVOLUTIONS_FILE = (
    Path(__file__).resolve().parents[2] / "database" / "data" / "pokemon_evolutions.json"
)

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


@dataclass(frozen=True)
class EvolutionUseResult:
    success: bool
    message: str


def required_friendship_for_evolution(current_stage: int) -> int:
    """Return the minimum friendship level required to evolve from `current_stage`."""
    return REQUIRED_FRIENDSHIP_BY_STAGE.get(current_stage, 20)


def _pokemon_elements(pokemon: Pokemon) -> set[str]:
    return {part.strip() for part in pokemon.element.split(",") if part.strip()}


def _load_evolution_chains() -> dict[str, list[str]]:
    if not EVOLUTIONS_FILE.exists():
        return {}
    return json.loads(EVOLUTIONS_FILE.read_text(encoding="utf-8"))


def get_evolution_candidates(stone_name: str) -> list[EvolutionCandidate]:
    """Return owned Pokémon that can evolve using `stone_name` based on real evolution chains."""
    owned_list = get_owned_pokemon()
    if not owned_list:
        return []

    catalog = get_all_pokemon()
    catalog_by_name = {p.name: p for p in catalog}
    evolution_chains = _load_evolution_chains()
    allowed_elements = STONE_ELEMENTS.get(stone_name)

    candidates: list[EvolutionCandidate] = []
    for owned in owned_list:
        current_poke = catalog_by_name.get(owned.name)
        if current_poke is None:
            continue
        if owned.friendship_level < required_friendship_for_evolution(current_poke.stage):
            continue

        next_names = evolution_chains.get(current_poke.name, [])
        if not next_names:
            continue

        target_pokes = [catalog_by_name[name] for name in next_names if name in catalog_by_name]
        if not target_pokes:
            continue

        matched_target: Pokemon | None = None
        if allowed_elements is None:
            matched_target = target_pokes[0]
        elif len(target_pokes) > 1:
            # Branched evolution (e.g. Eevee): pick the target whose element matches the stone
            for tp in target_pokes:
                if _pokemon_elements(tp) & allowed_elements:
                    matched_target = tp
                    break
        else:
            tp = target_pokes[0]
            if (_pokemon_elements(current_poke) & allowed_elements) or (
                _pokemon_elements(tp) & allowed_elements
            ):
                matched_target = tp

        if matched_target is None:
            continue

        candidates.append(
            EvolutionCandidate(
                owned_pokemon=owned,
                current_pokemon=current_poke,
                target_pokemon=matched_target,
            )
        )

    return candidates


def apply_evolution_stone(
    item: InventoryItem,
    candidate: EvolutionCandidate,
) -> EvolutionUseResult:
    """Apply an evolution stone to `candidate` and evolve it in the database."""
    if has_pokemon(candidate.target_pokemon.name):
        return EvolutionUseResult(
            success=False,
            message="Данный покемон уже имеется",
        )

    if not remove_inventory_item(item.item_name, 1):
        return EvolutionUseResult(
            success=False,
            message=f"Предмет {item.item_name} закончился в рюкзаке.",
        )

    if not evolve_owned_pokemon(
        candidate.owned_pokemon.id,
        candidate.target_pokemon.name,
    ):
        return EvolutionUseResult(
            success=False,
            message="Не удалось выполнить эволюцию.",
        )

    return EvolutionUseResult(
        success=True,
        message=(
            f"{candidate.current_pokemon.name} эволюционировал в {candidate.target_pokemon.name}!"
        ),
    )
