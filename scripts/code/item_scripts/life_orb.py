from __future__ import annotations

from dataclasses import dataclass

try:
    from ....database import (
        InventoryItem,
        get_owned_pokemon_by_name,
        get_player,
        remove_inventory_item,
        update_owned_pokemon_buffs,
        update_owned_pokemon_hp,
    )
except ImportError:
    from database import (
        InventoryItem,
        get_owned_pokemon_by_name,
        get_player,
        remove_inventory_item,
        update_owned_pokemon_buffs,
        update_owned_pokemon_hp,
    )

LIFE_ORB_ITEM_NAME = "Life Orb"
LIFE_ORB_BUFF_NAME = "Life Orb"
LIFE_ORB_ATTACK_MULTIPLIER = 1.5


@dataclass(frozen=True)
class LifeOrbUseResult:
    success: bool
    message: str
    pokemon_name: str = ""
    new_hp: int = 0


def has_life_orb(buffs: str) -> bool:
    """Return True if `Life Orb` is active in `buffs`."""
    return any(part.strip() == LIFE_ORB_BUFF_NAME for part in buffs.split(",") if part.strip())


def use_life_orb(item: InventoryItem) -> LifeOrbUseResult:
    """Apply Life Orb to the active Pokémon: halve HP, ×1.5 attack for 1 fight."""
    player = get_player()
    owned = get_owned_pokemon_by_name(player.active_pokemon)
    if owned is None:
        return LifeOrbUseResult(
            success=False,
            message="Нет выбранного покемона.",
        )

    if has_life_orb(owned.buffs):
        return LifeOrbUseResult(
            success=False,
            message=f"{LIFE_ORB_ITEM_NAME} уже активен на {owned.name}.",
            pokemon_name=owned.name,
            new_hp=owned.hp,
        )

    if not remove_inventory_item(item.item_name, 1):
        return LifeOrbUseResult(
            success=False,
            message=f"Предмет {item.item_name} закончился в рюкзаке.",
            pokemon_name=owned.name,
        )

    new_hp = max(1, owned.hp // 2) if owned.hp > 0 else 0
    update_owned_pokemon_hp(owned.pokemon_id, new_hp)

    existing_buffs = [part.strip() for part in owned.buffs.split(",") if part.strip()]
    existing_buffs.append(LIFE_ORB_BUFF_NAME)
    update_owned_pokemon_buffs(owned.pokemon_id, ", ".join(existing_buffs))

    return LifeOrbUseResult(
        success=True,
        message=(
            f"{LIFE_ORB_ITEM_NAME} применён к {owned.name}: "
            f"HP снижено до {new_hp}/{owned.max_hp}, атака ×1.5 на 1 бой."
        ),
        pokemon_name=owned.name,
        new_hp=new_hp,
    )
