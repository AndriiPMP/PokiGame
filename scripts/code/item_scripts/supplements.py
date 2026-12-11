from __future__ import annotations

from dataclasses import dataclass

try:
    from ....database import (
        InventoryItem,
        get_owned_pokemon_by_name,
        get_player,
        remove_inventory_item,
        update_owned_pokemon_friendship,
    )
    from .friendship_fruit import (
        FRUIT_FRIENDSHIP_XP,
        MAX_FRIENDSHIP_LEVEL,
        apply_friendship_xp,
        friendship_xp_required_for_next_level,
    )
except ImportError:
    from database import (
        InventoryItem,
        get_owned_pokemon_by_name,
        get_player,
        remove_inventory_item,
        update_owned_pokemon_friendship,
    )
    from scripts.code.item_scripts.friendship_fruit import (
        FRUIT_FRIENDSHIP_XP,
        MAX_FRIENDSHIP_LEVEL,
        apply_friendship_xp,
        friendship_xp_required_for_next_level,
    )

SUPPLEMENT_FRIENDSHIP_XP = FRUIT_FRIENDSHIP_XP + 5


@dataclass(frozen=True)
class SupplementUseResult:
    success: bool
    message: str
    pokemon_name: str = ""
    old_level: int = 0
    new_level: int = 0
    friendship_xp: int = 0
    gained_xp: int = 0


def use_supplement(item: InventoryItem) -> SupplementUseResult:
    """Use a supplement item on the player's active Pokémon to grant friendship XP."""
    player = get_player()
    owned = get_owned_pokemon_by_name(player.active_pokemon)
    if owned is None:
        return SupplementUseResult(
            success=False,
            message="Нет выбранного покемона.",
        )

    if owned.friendship_level >= MAX_FRIENDSHIP_LEVEL:
        return SupplementUseResult(
            success=False,
            message=f"У {owned.name} уже максимальный уровень дружбы ({MAX_FRIENDSHIP_LEVEL}).",
            pokemon_name=owned.name,
            old_level=owned.friendship_level,
            new_level=owned.friendship_level,
            friendship_xp=0,
        )

    if not remove_inventory_item(item.item_name, 1):
        return SupplementUseResult(
            success=False,
            message=f"Предмет {item.item_name} закончился в рюкзаке.",
            pokemon_name=owned.name,
        )

    progress = apply_friendship_xp(
        owned.friendship_level,
        owned.friendship_xp,
        SUPPLEMENT_FRIENDSHIP_XP,
    )
    update_owned_pokemon_friendship(
        owned.pokemon_id,
        progress.new_level,
        progress.xp,
    )

    if progress.levels_gained > 0:
        msg = (
            f"{owned.name} получил +{SUPPLEMENT_FRIENDSHIP_XP} опыта дружбы! "
            f"Уровень дружбы: {progress.old_level} → {progress.new_level}."
        )
    else:
        needed = friendship_xp_required_for_next_level(progress.new_level)
        msg = (
            f"{owned.name} получил +{SUPPLEMENT_FRIENDSHIP_XP} опыта дружбы "
            f"(ур. {progress.new_level}, {progress.xp}/{needed} XP)."
        )

    return SupplementUseResult(
        success=True,
        message=msg,
        pokemon_name=owned.name,
        old_level=progress.old_level,
        new_level=progress.new_level,
        friendship_xp=progress.xp,
        gained_xp=SUPPLEMENT_FRIENDSHIP_XP,
    )
