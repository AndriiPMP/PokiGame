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
    )

BATTLE_ITEM_BUFFS: dict[str, str] = {
    "X Attack": "+X-Attack",
    "X Defense": "+X-Defense",
    "X Speed": "+X-Speed",
    "X Sp. Atk": "+X-Sp.Atk",
    "X Sp. Def": "+X-Sp.Def",
    "X Accuracy": "+Accuracy",
    "Dire Hit": "+Crit",
    "Guard Spec.": "+Guard",
}


@dataclass(frozen=True)
class BattleItemUseResult:
    success: bool
    message: str
    pokemon_name: str = ""
    buff_added: str = ""


def get_battle_item_candidates(item_name: str) -> list[OwnedPokemon]:
    """Return owned Pokémon that do not yet have the buff granted by `item_name`."""
    buff_name = BATTLE_ITEM_BUFFS.get(item_name, f"+{item_name}")
    candidates: list[OwnedPokemon] = []
    for owned in get_owned_pokemon():
        existing_buffs = [part.strip() for part in owned.buffs.split(",") if part.strip()]
        if buff_name not in existing_buffs:
            candidates.append(owned)
    return candidates


def use_battle_item(
    item: InventoryItem,
    target_pokemon: OwnedPokemon | None = None,
) -> BattleItemUseResult:
    """Apply a battle item to `target_pokemon` (or active Pokémon): add its unique combat buff."""
    owned = target_pokemon
    if owned is None:
        player = get_player()
        owned = get_owned_pokemon_by_name(player.active_pokemon)
    if owned is None:
        return BattleItemUseResult(
            success=False,
            message="Нет выбранного покемона.",
        )

    buff_name = BATTLE_ITEM_BUFFS.get(item.item_name, f"+{item.item_name}")
    existing_buffs = [part.strip() for part in owned.buffs.split(",") if part.strip()]
    if buff_name in existing_buffs:
        return BattleItemUseResult(
            success=False,
            message="Уже применено",
            pokemon_name=owned.name,
        )

    if not remove_inventory_item(item.item_name, 1):
        return BattleItemUseResult(
            success=False,
            message=f"Предмет {item.item_name} закончился в рюкзаке.",
            pokemon_name=owned.name,
        )

    existing_buffs.append(buff_name)
    update_owned_pokemon_buffs(owned.pokemon_id, ", ".join(existing_buffs))

    return BattleItemUseResult(
        success=True,
        message=f"{owned.name} получил боевой баф {buff_name} (×1.15 к атаке до следующего боя).",
        pokemon_name=owned.name,
        buff_added=buff_name,
    )
