from __future__ import annotations

import random
from dataclasses import dataclass

try:
    from ...database import Pokemon, get_all_pokemon, get_owned_pokemon
    from .xp_progression import MAX_LEVEL
except ImportError:
    from database import Pokemon, get_all_pokemon, get_owned_pokemon
    from scripts.code.xp_progression import MAX_LEVEL


# --- Базовые функции шансов и рандома ---


def roll_chance(chance: float) -> bool:
    """Return True with probability `chance` in [0.0, 1.0]."""
    if chance <= 0.0:
        return False
    if chance >= 1.0:
        return True
    return random.random() < chance


def roll_weighted(weights: dict[str, float]) -> str:
    """Pick a key from `weights` proportionally to its weight."""
    keys = list(weights.keys())
    values = [max(0.0, w) for w in weights.values()]
    return random.choices(keys, weights=values, k=1)[0]


def roll_xp(min_xp: int, max_xp: int) -> int:
    """Return random XP amount in [min_xp, max_xp]."""
    low = max(0, min_xp)
    high = max(low, max_xp)
    return random.randint(low, high)


def roll_drop_count(max_count: int, extra_chance: float) -> int:
    """Always drop at least 1 Pokémon; each extra up to `max_count` rolls `extra_chance`."""
    count = 1
    while count < max(1, max_count) and roll_chance(extra_chance):
        count += 1
    return count


# --- Модели правил и результата дропа ---


@dataclass(frozen=True)
class PokeballDropRule:
    rarity_weights: dict[str, float]
    max_pokemon: int = 1
    extra_pokemon_chance: float = 0.0
    min_xp: int = 5
    max_xp: int = 15
    allowed_elements: tuple[str, ...] | None = None
    only_stage_one: bool = True
    only_owned: bool = False


@dataclass
class PokemonDrop:
    pokemon: Pokemon
    gained_xp: int


# --- Правила выпадения для каждого покебола (switch / match) ---


def get_pokeball_rule(pokeball_name: str) -> PokeballDropRule:
    match pokeball_name:
        # Классовые покеболы (больше покемонов, выше опыт, открываются редкие классы)
        case "Poke Ball":
            return PokeballDropRule(
                rarity_weights={"Common": 1.0},
                max_pokemon=2,
                extra_pokemon_chance=0.25,
                min_xp=5,
                max_xp=15,
            )
        case "Premier Ball":
            return PokeballDropRule(
                rarity_weights={"Common": 0.85, "Starter": 0.15},
                max_pokemon=3,
                extra_pokemon_chance=0.35,
                min_xp=10,
                max_xp=25,
            )
        case "Great Ball":
            return PokeballDropRule(
                rarity_weights={
                    "Common": 0.68,
                    "Starter": 0.27,
                    "Pseudo-Legendary": 0.05,
                },
                max_pokemon=5,
                extra_pokemon_chance=0.45,
                min_xp=15,
                max_xp=60,
            )
        case "Ultra Ball":
            return PokeballDropRule(
                rarity_weights={
                    "Common": 0.45,
                    "Starter": 0.33,
                    "Pseudo-Legendary": 0.17,
                    "Legendary": 0.05,
                },
                max_pokemon=8,
                extra_pokemon_chance=0.55,
                min_xp=30,
                max_xp=150,
            )
        case "Master Ball":
            return PokeballDropRule(
                rarity_weights={
                    "Common": 0.20,
                    "Starter": 0.25,
                    "Pseudo-Legendary": 0.25,
                    "Legendary": 0.22,
                    "Mythical": 0.08,
                },
                max_pokemon=8,
                extra_pokemon_chance=0.60,
                min_xp=50,
                max_xp=200,
            )

        # Покебол повторения (только покемоны, которые уже есть у игрока)
        case "Repeat Ball":
            return PokeballDropRule(
                rarity_weights={},
                max_pokemon=4,
                extra_pokemon_chance=0.45,
                min_xp=20,
                max_xp=70,
                only_stage_one=False,
                only_owned=True,
            )

        # Стихийные и особые покеболы
        case "Dive Ball":
            return PokeballDropRule(
                rarity_weights={"Common": 0.75, "Starter": 0.25},
                max_pokemon=2,
                extra_pokemon_chance=0.30,
                min_xp=10,
                max_xp=25,
                allowed_elements=("Water",),
            )
        case "Lure Ball":
            return PokeballDropRule(
                rarity_weights={"Common": 0.75, "Starter": 0.25},
                max_pokemon=2,
                extra_pokemon_chance=0.30,
                min_xp=10,
                max_xp=25,
                allowed_elements=("Water", "Ice"),
            )
        case "Net Ball":
            return PokeballDropRule(
                rarity_weights={"Common": 0.80, "Starter": 0.20},
                max_pokemon=2,
                extra_pokemon_chance=0.30,
                min_xp=10,
                max_xp=25,
                allowed_elements=("Water", "Bug"),
            )
        case "Sport Ball":
            return PokeballDropRule(
                rarity_weights={"Common": 1.0},
                max_pokemon=2,
                extra_pokemon_chance=0.35,
                min_xp=12,
                max_xp=28,
                allowed_elements=("Bug",),
            )
        case "Dusk Ball":
            return PokeballDropRule(
                rarity_weights={"Common": 0.75, "Pseudo-Legendary": 0.25},
                max_pokemon=2,
                extra_pokemon_chance=0.30,
                min_xp=15,
                max_xp=35,
                allowed_elements=("Dark", "Ghost"),
            )
        case "Moon Ball":
            return PokeballDropRule(
                rarity_weights={"Common": 0.80, "Pseudo-Legendary": 0.20},
                max_pokemon=2,
                extra_pokemon_chance=0.30,
                min_xp=15,
                max_xp=35,
                allowed_elements=("Fairy", "Psychic"),
            )
        case "Beast Ball":
            return PokeballDropRule(
                rarity_weights={"Ultra Beast": 1.0},
                max_pokemon=1,
                extra_pokemon_chance=0.0,
                min_xp=35,
                max_xp=75,
            )
        case _:
            return PokeballDropRule(
                rarity_weights={"Common": 1.0},
                max_pokemon=2,
                extra_pokemon_chance=0.25,
                min_xp=5,
                max_xp=15,
            )


def _matches_elements(pokemon: Pokemon, allowed_elements: tuple[str, ...] | None) -> bool:
    if not allowed_elements:
        return True
    pokemon_elements = {e.strip() for e in pokemon.element.split(",") if e.strip()}
    return bool(pokemon_elements.intersection(allowed_elements))


def roll_pokeball_drops(pokeball_name: str) -> list[PokemonDrop]:
    """Roll 1..max_pokemon drops and random XP according to `pokeball_name` rules."""
    rule = get_pokeball_rule(pokeball_name)
    all_pokemon = get_all_pokemon()

    owned_list = get_owned_pokemon()
    maxed_ids = {op.pokemon_id for op in owned_list if op.level >= MAX_LEVEL}

    if rule.only_owned:
        owned_ids = {op.pokemon_id for op in owned_list if op.pokemon_id not in maxed_ids}
        candidates = [p for p in all_pokemon if p.id in owned_ids]
    else:
        candidates = [
            p
            for p in all_pokemon
            if p.id not in maxed_ids
            and (not rule.only_stage_one or p.stage == 1)
            and _matches_elements(p, rule.allowed_elements)
        ]

    if not candidates:
        return []

    by_rarity: dict[str, list[Pokemon]] = {}
    for p in candidates:
        by_rarity.setdefault(p.rarity, []).append(p)

    available_weights = {
        rarity: weight
        for rarity, weight in rule.rarity_weights.items()
        if rarity in by_rarity and weight > 0
    }
    if not available_weights:
        available_weights = {rarity: 1.0 for rarity in by_rarity}

    drop_count = roll_drop_count(rule.max_pokemon, rule.extra_pokemon_chance)
    drops: list[PokemonDrop] = []
    for _ in range(drop_count):
        chosen_rarity = roll_weighted(available_weights)
        chosen_pokemon = random.choice(by_rarity[chosen_rarity])
        gained_xp = roll_xp(rule.min_xp, rule.max_xp)
        drops.append(PokemonDrop(pokemon=chosen_pokemon, gained_xp=gained_xp))

    return drops
