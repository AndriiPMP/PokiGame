from __future__ import annotations

from dataclasses import dataclass

try:
    from ....database import (
        InventoryItem,
        OwnedPokemon,
        get_owned_pokemon,
        get_owned_pokemon_by_name,
        get_player,
        remove_inventory_item,
        update_owned_pokemon_buffs,
        update_owned_pokemon_friendship,
    )
    from .friendship_fruit import (
        FRUIT_FRIENDSHIP_XP,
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
        get_owned_pokemon,
        get_owned_pokemon_by_name,
        get_player,
        remove_inventory_item,
        update_owned_pokemon_buffs,
        update_owned_pokemon_friendship,
    )
    from scripts.code.item_scripts.friendship_fruit import (
        FRUIT_FRIENDSHIP_XP,
        MAX_FRIENDSHIP_LEVEL,
        apply_friendship_xp,
        friendship_xp_required_for_next_level,
    )
    from scripts.code.item_scripts.soothe_bell import (
        SOOTHE_BELL_FRIENDSHIP_MULTIPLIER,
        consume_soothe_bell_use,
        has_soothe_bell,
    )

SUPPLEMENT_FRIENDSHIP_XP = FRUIT_FRIENDSHIP_XP + 5

SUPPLEMENT_BUFFS: dict[str, str] = {
    "HP Up": "+Health",
    "Protein": "+Attack",
    "Iron": "+Defense",
    "Calcium": "+Abilities",
    "Zinc": "+Resistance",
    "Carbos": "+Speed",
}


@dataclass(frozen=True)
class SupplementUseResult:
    success: bool
    message: str
    pokemon_name: str = ""
    buff_added: str = ""
    old_level: int = 0
    new_level: int = 0
    friendship_xp: int = 0
    gained_xp: int = 0


def get_supplement_candidates(item_name: str) -> list[OwnedPokemon]:
    """Return owned Pokémon that do not yet have the buff granted by `item_name`."""
    buff_name = SUPPLEMENT_BUFFS.get(item_name, f"+{item_name}")
    candidates: list[OwnedPokemon] = []
    for owned in get_owned_pokemon():
        existing_buffs = [part.strip() for part in owned.buffs.split(",") if part.strip()]
        if buff_name not in existing_buffs:
            candidates.append(owned)
    return candidates


def use_supplement(
    item: InventoryItem,
    target_pokemon: OwnedPokemon | None = None,
) -> SupplementUseResult:
    """Use a supplement on `target_pokemon` (or active Pokémon): add buff and friendship XP."""
    owned = target_pokemon
    if owned is None:
        player = get_player()
        owned = get_owned_pokemon_by_name(player.active_pokemon)
    if owned is None:
        return SupplementUseResult(
            success=False,
            message="Нет выбранного покемона.",
        )

    buff_name = SUPPLEMENT_BUFFS.get(item.item_name, f"+{item.item_name}")
    existing_buffs = [part.strip() for part in owned.buffs.split(",") if part.strip()]
    if buff_name in existing_buffs:
        return SupplementUseResult(
            success=False,
            message="Уже применено",
            pokemon_name=owned.name,
            old_level=owned.friendship_level,
            new_level=owned.friendship_level,
            friendship_xp=owned.friendship_xp,
        )

    if not remove_inventory_item(item.item_name, 1):
        return SupplementUseResult(
            success=False,
            message=f"Предмет {item.item_name} закончился в рюкзаке.",
            pokemon_name=owned.name,
        )

    existing_buffs.append(buff_name)
    updated_buffs = ", ".join(existing_buffs)
    update_owned_pokemon_buffs(owned.pokemon_id, updated_buffs)

    if owned.friendship_level >= MAX_FRIENDSHIP_LEVEL:
        return SupplementUseResult(
            success=True,
            message=(
                f"{owned.name} получил баф {buff_name}! "
                f"Уровень дружбы уже максимальный ({MAX_FRIENDSHIP_LEVEL})."
            ),
            pokemon_name=owned.name,
            buff_added=buff_name,
            old_level=owned.friendship_level,
            new_level=owned.friendship_level,
            friendship_xp=0,
            gained_xp=0,
        )

    bell_active = has_soothe_bell(updated_buffs)
    gained_xp = (
        round(SUPPLEMENT_FRIENDSHIP_XP * SOOTHE_BELL_FRIENDSHIP_MULTIPLIER)
        if bell_active
        else SUPPLEMENT_FRIENDSHIP_XP
    )
    progress = apply_friendship_xp(
        owned.friendship_level,
        owned.friendship_xp,
        gained_xp,
    )
    update_owned_pokemon_friendship(
        owned.pokemon_id,
        progress.new_level,
        progress.xp,
    )
    if bell_active:
        consume_soothe_bell_use(owned.pokemon_id, updated_buffs)

    if progress.levels_gained > 0:
        msg = (
            f"{owned.name} получил баф {buff_name} и +{gained_xp} опыта дружбы! "
            f"Уровень дружбы: {progress.old_level} → {progress.new_level}."
        )
    else:
        needed = friendship_xp_required_for_next_level(progress.new_level)
        msg = (
            f"{owned.name} получил баф {buff_name} и +{gained_xp} опыта дружбы "
            f"(ур. {progress.new_level}, {progress.xp}/{needed} XP)."
        )

    return SupplementUseResult(
        success=True,
        message=msg,
        pokemon_name=owned.name,
        buff_added=buff_name,
        old_level=progress.old_level,
        new_level=progress.new_level,
        friendship_xp=progress.xp,
        gained_xp=gained_xp,
    )
