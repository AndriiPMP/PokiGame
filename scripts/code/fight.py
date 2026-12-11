from __future__ import annotations

import random
from dataclasses import dataclass

try:
    from ...database import (
        Pokemon,
        add_inventory_item,
        clear_owned_pokemon_buffs,
        get_owned_pokemon_abilities,
        get_owned_pokemon_by_name,
        get_player,
        get_pokemon_by_name,
        update_owned_pokemon_buffs,
        update_owned_pokemon_hp,
        update_pokemon_power,
    )
    from .item_scripts.passive_items import (
        CHOICE_BAND_ITEM_NAME,
        CHOICE_SCARF_ITEM_NAME,
        CHOICE_SCARF_LOOT_MULTIPLIER,
        EVERSTONE_ITEM_NAME,
        FOCUS_SASH_ITEM_NAME,
        LEFTOVERS_HEAL_RATIO,
        LEFTOVERS_ITEM_NAME,
        get_timed_buff_remaining,
        set_timed_buff_remaining,
    )
    from .item_scripts.quick_claw import (
        QUICK_CLAW_DODGE_CHANCE,
        get_quick_claw_remaining,
        set_quick_claw_remaining,
    )
    from .power_calculation import MAX_ACTIVE_SKILLS, calculate_pokemon_power
    from .skill_xp_progression import skill_total_xp
except ImportError:
    from database import (
        Pokemon,
        add_inventory_item,
        clear_owned_pokemon_buffs,
        get_owned_pokemon_abilities,
        get_owned_pokemon_by_name,
        get_player,
        get_pokemon_by_name,
        update_owned_pokemon_buffs,
        update_owned_pokemon_hp,
        update_pokemon_power,
    )
    from scripts.code.item_scripts.passive_items import (
        CHOICE_BAND_ITEM_NAME,
        CHOICE_SCARF_ITEM_NAME,
        CHOICE_SCARF_LOOT_MULTIPLIER,
        EVERSTONE_ITEM_NAME,
        FOCUS_SASH_ITEM_NAME,
        LEFTOVERS_HEAL_RATIO,
        LEFTOVERS_ITEM_NAME,
        get_timed_buff_remaining,
        set_timed_buff_remaining,
    )
    from scripts.code.item_scripts.quick_claw import (
        QUICK_CLAW_DODGE_CHANCE,
        get_quick_claw_remaining,
        set_quick_claw_remaining,
    )
    from scripts.code.power_calculation import MAX_ACTIVE_SKILLS, calculate_pokemon_power
    from scripts.code.skill_xp_progression import skill_total_xp

FIGHT_POWER_MULTIPLIER: float = 1.15
ZERO_DAMAGE_POWER_RATIO: float = 0.25
DEBUFF_CHANCE: float = 0.40
FIGHT_DEBUFFS: tuple[str, ...] = (
    "-Poison",
    "-Burn",
    "-Paralysis",
    "-Freeze",
    "-Sleep",
)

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
    hp_lost: int = 0
    remaining_hp: int = 0
    debuff_applied: str = ""
    success: bool = True
    error_message: str = ""


def has_negative_buff(buffs: str) -> bool:
    """Return True if `buffs` contains any negative effect starting with '-'."""
    return any(part.strip().startswith("-") for part in buffs.split(",") if part.strip())


def calculate_fight_hp_loss(
    max_hp: int,
    player_attack: float,
    enemy_power: float,
) -> int:
    """Calculate HP lost by the attacker based on enemy_power / player_attack ratio.

    - Equal power (ratio >= 1.0): loses `max_hp - 1` (leaves 1 HP from full).
    - Slightly stronger (e.g. 21 vs 20 at 20 max_hp): leaves 2 HP.
    - Much stronger (ratio <= ZERO_DAMAGE_POWER_RATIO): loses 0 HP.
    """
    safe_max_hp = max(1, int(max_hp))
    if player_attack <= 0 or enemy_power <= 0:
        return 0
    ratio = enemy_power / player_attack
    if ratio >= 1.0:
        return safe_max_hp - 1
    if ratio <= ZERO_DAMAGE_POWER_RATIO:
        return 0
    scaled = (ratio - ZERO_DAMAGE_POWER_RATIO) / (1.0 - ZERO_DAMAGE_POWER_RATIO)
    return max(0, min(safe_max_hp - 1, round((safe_max_hp - 1) * scaled)))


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
    """Attack a Pokémon: deduct HP, scale enemy power by 1.15, clear buffs, and grant drops."""
    old_power = float(pokemon.power)

    hp_lost = 0
    remaining_hp = 0
    debuff_applied = ""
    loot_multiplier = 1.0
    player = get_player()
    owned = get_owned_pokemon_by_name(player.active_pokemon)
    if owned is not None:
        catalog_poke = get_pokemon_by_name(owned.name)
        stage = catalog_poke.stage if catalog_poke is not None else 1
        ability_stats = {ab.ability_name: ab for ab in get_owned_pokemon_abilities(owned.id)}
        owned_abilities = [a.strip() for a in owned.ability.split(",") if a.strip()][
            :MAX_ACTIVE_SKILLS
        ]
        skill_xps = [
            skill_total_xp(ability_stats[ab].level, ability_stats[ab].xp)
            if ab in ability_stats
            else 0
            for ab in owned_abilities
        ]
        player_attack = calculate_pokemon_power(
            owned.max_hp,
            skill_xps,
            stage=stage,
            buffs=owned.buffs,
        )

        expected_hp_loss = calculate_fight_hp_loss(owned.max_hp, player_attack, old_power)
        if owned.hp <= 0 or owned.hp <= expected_hp_loss:
            return FightResult(
                pokemon_name=pokemon.name,
                old_power=old_power,
                new_power=old_power,
                rewards=[],
                hp_lost=0,
                remaining_hp=owned.hp,
                success=False,
                error_message="У покемона не хватает здоровья. Пожалуйста, вылечите его.",
            )

        quick_claw_left = get_quick_claw_remaining(owned.buffs)
        focus_sash_left = get_timed_buff_remaining(owned.buffs, FOCUS_SASH_ITEM_NAME)
        leftovers_left = get_timed_buff_remaining(owned.buffs, LEFTOVERS_ITEM_NAME)
        choice_band_left = get_timed_buff_remaining(owned.buffs, CHOICE_BAND_ITEM_NAME)
        choice_scarf_left = get_timed_buff_remaining(owned.buffs, CHOICE_SCARF_ITEM_NAME)
        everstone_left = get_timed_buff_remaining(owned.buffs, EVERSTONE_ITEM_NAME)

        if choice_scarf_left > 0:
            loot_multiplier = CHOICE_SCARF_LOOT_MULTIPLIER

        if quick_claw_left > 0 and random.random() < QUICK_CLAW_DODGE_CHANCE:
            hp_lost = 0
        else:
            hp_lost = expected_hp_loss
        remaining_hp = max(0, owned.hp - hp_lost)

        if leftovers_left > 0 and remaining_hp < owned.max_hp:
            heal_amount = max(1, round(owned.max_hp * LEFTOVERS_HEAL_RATIO))
            remaining_hp = min(owned.max_hp, remaining_hp + heal_amount)

        if remaining_hp != owned.hp:
            update_owned_pokemon_hp(owned.pokemon_id, remaining_hp)

        non_combat_buffs = [
            part.strip()
            for part in owned.buffs.split(",")
            if part.strip()
            and not part.strip().startswith("-")
            and (everstone_left > 0 or not part.strip().startswith("+"))
            and part.strip() != "Life Orb"
        ]
        if focus_sash_left <= 0 and random.random() < DEBUFF_CHANCE:
            debuff_applied = random.choice(FIGHT_DEBUFFS)
            non_combat_buffs.append(debuff_applied)
        new_buffs_str = ", ".join(non_combat_buffs)
        if quick_claw_left > 0:
            new_buffs_str = set_quick_claw_remaining(new_buffs_str, quick_claw_left - 1)
        if focus_sash_left > 0:
            new_buffs_str = set_timed_buff_remaining(
                new_buffs_str, FOCUS_SASH_ITEM_NAME, focus_sash_left - 1
            )
        if leftovers_left > 0:
            new_buffs_str = set_timed_buff_remaining(
                new_buffs_str, LEFTOVERS_ITEM_NAME, leftovers_left - 1
            )
        if choice_band_left > 0:
            new_buffs_str = set_timed_buff_remaining(
                new_buffs_str, CHOICE_BAND_ITEM_NAME, choice_band_left - 1
            )
        if choice_scarf_left > 0:
            new_buffs_str = set_timed_buff_remaining(
                new_buffs_str, CHOICE_SCARF_ITEM_NAME, choice_scarf_left - 1
            )
        if everstone_left > 0:
            new_buffs_str = set_timed_buff_remaining(
                new_buffs_str, EVERSTONE_ITEM_NAME, everstone_left - 1
            )
        if new_buffs_str != owned.buffs:
            if new_buffs_str:
                update_owned_pokemon_buffs(owned.pokemon_id, new_buffs_str)
            else:
                clear_owned_pokemon_buffs(owned.pokemon_id)

    new_power = round(old_power * FIGHT_POWER_MULTIPLIER, 4)
    update_pokemon_power(pokemon.id, new_power)

    rewards = roll_fight_rewards(pokemon.rarity)
    if loot_multiplier > 1.0:
        rewards = [
            FightReward(
                item_name=r.item_name,
                quantity=max(r.quantity + 1, round(r.quantity * loot_multiplier)),
                asset_path=r.asset_path,
            )
            for r in rewards
        ]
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
        hp_lost=hp_lost,
        remaining_hp=remaining_hp,
        debuff_applied=debuff_applied,
    )
