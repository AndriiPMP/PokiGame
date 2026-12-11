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
        update_owned_pokemon_progress,
    )
    from ..xp_progression import MAX_LEVEL, apply_xp
except ImportError:
    from database import (
        InventoryItem,
        OwnedPokemon,
        get_owned_pokemon,
        get_owned_pokemon_by_name,
        get_player,
        remove_inventory_item,
        update_owned_pokemon_progress,
    )
    from scripts.code.xp_progression import MAX_LEVEL, apply_xp

EXP_SHARE_ITEM_NAME = "Exp. Share"


@dataclass(frozen=True)
class ExpShareUseResult:
    success: bool
    message: str
    source_name: str = ""
    target_name: str = ""
    transferred_xp: int = 0
    target_new_level: int = 0


def get_exp_share_source() -> OwnedPokemon | None:
    """Return the player's active Pokémon if it has > 0 XP on its current level."""
    player = get_player()
    owned = get_owned_pokemon_by_name(player.active_pokemon)
    if owned is None or owned.xp <= 0:
        return None
    return owned


def get_exp_share_candidates() -> list[OwnedPokemon]:
    """Return owned Pokémon (other than active) below MAX_LEVEL that can receive XP."""
    source = get_exp_share_source()
    if source is None:
        return []
    return [
        owned
        for owned in get_owned_pokemon()
        if owned.pokemon_id != source.pokemon_id and owned.level < MAX_LEVEL
    ]


def use_exp_share(
    item: InventoryItem,
    target_pokemon: OwnedPokemon,
) -> ExpShareUseResult:
    """Transfer all current-level XP from active Pokémon to `target_pokemon`."""
    source = get_exp_share_source()
    if source is None:
        return ExpShareUseResult(
            success=False,
            message="Нельзя применить к этому покемону: недостаточно опыта.",
        )

    if target_pokemon.pokemon_id == source.pokemon_id:
        return ExpShareUseResult(
            success=False,
            message="Нельзя перенести опыт на того же самого покемона.",
            source_name=source.name,
            target_name=target_pokemon.name,
        )

    if target_pokemon.level >= MAX_LEVEL:
        return ExpShareUseResult(
            success=False,
            message=f"У {target_pokemon.name} уже максимальный уровень ({MAX_LEVEL}).",
            source_name=source.name,
            target_name=target_pokemon.name,
        )

    if not remove_inventory_item(item.item_name, 1):
        return ExpShareUseResult(
            success=False,
            message=f"Предмет {item.item_name} закончился в рюкзаке.",
            source_name=source.name,
            target_name=target_pokemon.name,
        )

    transferred_xp = source.xp
    update_owned_pokemon_progress(source.pokemon_id, source.level, 0)

    progress = apply_xp(
        target_pokemon.level,
        target_pokemon.xp,
        transferred_xp,
        buffs=target_pokemon.buffs,
    )
    update_owned_pokemon_progress(
        target_pokemon.pokemon_id,
        progress.new_level,
        progress.xp,
    )

    if progress.levels_gained > 0:
        msg = (
            f"Перенесено {transferred_xp} XP от {source.name} к {target_pokemon.name}! "
            f"Уровень {target_pokemon.name}: {progress.old_level} → {progress.new_level}."
        )
    else:
        msg = f"Перенесено {transferred_xp} XP от {source.name} к {target_pokemon.name}."

    return ExpShareUseResult(
        success=True,
        message=msg,
        source_name=source.name,
        target_name=target_pokemon.name,
        transferred_xp=transferred_xp,
        target_new_level=progress.new_level,
    )
