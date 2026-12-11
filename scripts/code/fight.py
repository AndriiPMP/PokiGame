from __future__ import annotations

import random
from dataclasses import dataclass

try:
    from ...database import (
        Pokemon,
        add_inventory_item,
        clear_owned_pokemon_buffs,
        get_owned_pokemon_by_name,
        get_player,
        update_pokemon_power,
    )
except ImportError:
    from database import (
        Pokemon,
        add_inventory_item,
        clear_owned_pokemon_buffs,
        get_owned_pokemon_by_name,
        get_player,
        update_pokemon_power,
    )

FIGHT_POWER_MULTIPLIER: float = 1.15

# (item_name, min_quantity, max_quantity) per defeated Pokémon rarity
FIGHT_REWARD_TABLES: dict[str, tuple[tuple[str, int, int], ...]] = {
    "Common": (("Poke Ball", 0, 3),),
    "Starter": (
        ("Poke Ball", 1, 5),
        ("Premier Ball", 0, 3),
    ),
    "Pseudo-Legendary": (
        ("Poke Ball", 2, 7),
        ("Premier Ball", 1, 5),
        ("Great Ball", 0, 3),
    ),
    "Ultra Beast": (
        ("Poke Ball", 4, 8),
        ("Premier Ball", 3, 7),
        ("Great Ball", 1, 5),
        ("Ultra Ball", 0, 3),
        ("Beast Ball", 0, 2),
    ),
    "Legendary": (
        ("Poke Ball", 6, 10),
        ("Premier Ball", 6, 10),
        ("Great Ball", 3, 6),
        ("Ultra Ball", 2, 5),
        ("Beast Ball", 1, 3),
        ("Master Ball", 0, 2),
    ),
    "Mythical": (
        ("Poke Ball", 6, 10),
        ("Premier Ball", 6, 10),
        ("Great Ball", 4, 8),
        ("Ultra Ball", 3, 6),
        ("Beast Ball", 2, 5),
        ("Master Ball", 1, 3),
    ),
}


@dataclass(frozen=True)
class FightReward:
    item_name: str
    quantity: int
    asset_path: str


@dataclass(frozen=True)
class FightResult:
    pokemon_name: str
    old_power: float
    new_power: float
    rewards: list[FightReward]


def roll_fight_rewards(rarity: str) -> list[FightReward]:
    """Roll Pokéball drops for defeating a Pokémon of the given rarity."""
    table = FIGHT_REWARD_TABLES.get(rarity, FIGHT_REWARD_TABLES["Common"])
    rewards: list[FightReward] = []
    for item_name, min_qty, max_qty in table:
        qty = random.randint(min_qty, max_qty)
        if qty > 0:
            rewards.append(
                FightReward(
                    item_name=item_name,
                    quantity=qty,
                    asset_path=f"pokeballs/{item_name}.png",
                )
            )
    return rewards


def attack_pokemon(pokemon: Pokemon) -> FightResult:
    """Attack a Pokémon: multiply its power by 1.15, clear active Pokémon buffs, and grant drops."""
    old_power = float(pokemon.power)
    new_power = round(old_power * FIGHT_POWER_MULTIPLIER, 4)
    update_pokemon_power(pokemon.id, new_power)

    player = get_player()
    owned = get_owned_pokemon_by_name(player.active_pokemon)
    if owned is not None and owned.buffs:
        clear_owned_pokemon_buffs(owned.pokemon_id)

    rewards = roll_fight_rewards(pokemon.rarity)
    for reward in rewards:
        add_inventory_item(
            item_name=reward.item_name,
            quantity=reward.quantity,
            category="pokeballs",
            asset_path=reward.asset_path,
        )

    return FightResult(
        pokemon_name=pokemon.name,
        old_power=old_power,
        new_power=new_power,
        rewards=rewards,
    )
