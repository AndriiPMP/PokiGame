from __future__ import annotations

from dataclasses import dataclass

try:
    from ....database import (
        InventoryItem,
        OwnedPokemon,
        get_inventory_item,
        get_owned_pokemon,
        get_owned_pokemon_by_name,
        get_player,
        remove_inventory_item,
        update_owned_pokemon_friendship,
        update_owned_pokemon_progress,
    )
    from ..xp_progression import MAX_LEVEL
    from .friendship_fruit import (
        MAX_FRIENDSHIP_LEVEL,
        apply_friendship_xp,
        friendship_xp_required_for_next_level,
    )
    from .soothe_bell import (
        SOOTHE_BELL_FRIENDSHIP_MULTIPLIER,
        consume_soothe_bell_use,
        has_soothe_bell,
    )
except ImportError:
    from database import (
        InventoryItem,
        OwnedPokemon,
        get_inventory_item,
        get_owned_pokemon,
        get_owned_pokemon_by_name,
        get_player,
        remove_inventory_item,
        update_owned_pokemon_friendship,
        update_owned_pokemon_progress,
    )
    from scripts.code.item_scripts.friendship_fruit import (
        MAX_FRIENDSHIP_LEVEL,
        apply_friendship_xp,
        friendship_xp_required_for_next_level,
    )
    from scripts.code.item_scripts.soothe_bell import (
        SOOTHE_BELL_FRIENDSHIP_MULTIPLIER,
        consume_soothe_bell_use,
        has_soothe_bell,
    )
    from scripts.code.xp_progression import MAX_LEVEL

RARE_CANDY_FRIENDSHIP_XP_PER_CANDY = 35


@dataclass(frozen=True)
class RareCandyUseResult:
    success: bool
    message: str
    pokemon_name: str = ""
    candies_used: int = 0
    old_level: int = 0
    new_level: int = 0
    old_friendship_level: int = 0
    new_friendship_level: int = 0
    gained_friendship_xp: int = 0


def get_rare_candy_candidates(item_name: str = "Rare Candy") -> list[OwnedPokemon]:
    """Return owned Pokémon below MAX_LEVEL whose level <= available Rare Candy quantity."""
    inv_item = get_inventory_item(item_name)
    available = inv_item.quantity if inv_item is not None else 0
    if available <= 0:
        return []
    return [
        owned
        for owned in get_owned_pokemon()
        if owned.level < MAX_LEVEL and max(1, owned.level) <= available
    ]


def use_rare_candy(
    item: InventoryItem,
    target_pokemon: OwnedPokemon | None = None,
) -> RareCandyUseResult:
    """Use Rare Candy: costs `level` candies for +1 level and +35*N friendship XP."""
    owned = target_pokemon
    if owned is None:
        player = get_player()
        owned = get_owned_pokemon_by_name(player.active_pokemon)
    if owned is None:
        return RareCandyUseResult(
            success=False,
            message="Нет выбранного покемона.",
        )

    if owned.level >= MAX_LEVEL:
        return RareCandyUseResult(
            success=False,
            message=f"У {owned.name} уже максимальный уровень ({MAX_LEVEL}).",
            pokemon_name=owned.name,
            old_level=owned.level,
            new_level=owned.level,
        )

    required_candies = max(1, owned.level)
    inv_item = get_inventory_item(item.item_name)
    available = inv_item.quantity if inv_item is not None else 0
    if available < required_candies:
        return RareCandyUseResult(
            success=False,
            message=(
                f"Недостаточно {item.item_name} для повышения уровня {owned.name}: "
                f"нужно {required_candies}, у вас {available}."
            ),
            pokemon_name=owned.name,
            old_level=owned.level,
            new_level=owned.level,
        )

    if not remove_inventory_item(item.item_name, required_candies):
        return RareCandyUseResult(
            success=False,
            message=f"Не удалось списать {required_candies} × {item.item_name}.",
            pokemon_name=owned.name,
        )

    new_level = min(MAX_LEVEL, owned.level + 1)
    new_xp = 0 if new_level >= MAX_LEVEL else owned.xp
    update_owned_pokemon_progress(owned.pokemon_id, new_level, new_xp)

    if owned.friendship_level >= MAX_FRIENDSHIP_LEVEL:
        return RareCandyUseResult(
            success=True,
            message=(
                f"{owned.name} повысил уровень: {owned.level} → {new_level} "
                f"(использовано {required_candies} × {item.item_name})."
            ),
            pokemon_name=owned.name,
            candies_used=required_candies,
            old_level=owned.level,
            new_level=new_level,
            old_friendship_level=owned.friendship_level,
            new_friendship_level=owned.friendship_level,
            gained_friendship_xp=0,
        )

    bell_active = has_soothe_bell(owned.buffs)
    base_friendship_xp = required_candies * RARE_CANDY_FRIENDSHIP_XP_PER_CANDY
    gained_friendship_xp = (
        round(base_friendship_xp * SOOTHE_BELL_FRIENDSHIP_MULTIPLIER)
        if bell_active
        else base_friendship_xp
    )
    friendship_progress = apply_friendship_xp(
        owned.friendship_level,
        owned.friendship_xp,
        gained_friendship_xp,
    )
    update_owned_pokemon_friendship(
        owned.pokemon_id,
        friendship_progress.new_level,
        friendship_progress.xp,
    )
    if bell_active:
        consume_soothe_bell_use(owned.pokemon_id, owned.buffs)

    if friendship_progress.levels_gained > 0:
        friendship_text = (
            f"+{gained_friendship_xp} опыта дружбы "
            f"(ур. дружбы: {friendship_progress.old_level} → {friendship_progress.new_level})"
        )
    else:
        needed = friendship_xp_required_for_next_level(friendship_progress.new_level)
        friendship_text = (
            f"+{gained_friendship_xp} опыта дружбы "
            f"(ур. {friendship_progress.new_level}, {friendship_progress.xp}/{needed} XP)"
        )

    return RareCandyUseResult(
        success=True,
        message=(
            f"{owned.name} повысил уровень: {owned.level} → {new_level} "
            f"(использовано {required_candies} × {item.item_name}) и получил {friendship_text}."
        ),
        pokemon_name=owned.name,
        candies_used=required_candies,
        old_level=owned.level,
        new_level=new_level,
        old_friendship_level=friendship_progress.old_level,
        new_friendship_level=friendship_progress.new_level,
        gained_friendship_xp=gained_friendship_xp,
    )
