from __future__ import annotations

from aqt.qt import QDialog, QWidget

try:
    from ...database import (
        InventoryItem,
        add_owned_pokemon,
        get_owned_pokemon_by_name,
        remove_inventory_item,
        update_owned_pokemon_progress,
    )
    from ..windows.get_pokemons import GetPokemonsWindow, OpenedPokemonEntry
    from .pokeball_drop import roll_pokeball_drops
    from .xp_progression import apply_xp, xp_required_for_next_level
except ImportError:
    from database import (
        InventoryItem,
        add_owned_pokemon,
        get_owned_pokemon_by_name,
        remove_inventory_item,
        update_owned_pokemon_progress,
    )
    from scripts.code.pokeball_drop import roll_pokeball_drops
    from scripts.code.xp_progression import apply_xp, xp_required_for_next_level
    from scripts.windows.get_pokemons import GetPokemonsWindow, OpenedPokemonEntry


def is_pokeball(item: InventoryItem) -> bool:
    return item.category == "pokeballs" or item.asset_path.startswith("pokeballs/")


def _open_pokeball(item: InventoryItem) -> list[OpenedPokemonEntry]:
    drops = roll_pokeball_drops(item.item_name)
    if not drops:
        return []

    if not remove_inventory_item(item.item_name, 1):
        return []

    entries: list[OpenedPokemonEntry] = []
    for drop in drops:
        existing = get_owned_pokemon_by_name(drop.pokemon.name)
        if existing is None:
            add_owned_pokemon(drop.pokemon.name)
            entries.append(
                OpenedPokemonEntry(
                    pokemon=drop.pokemon,
                    is_new=True,
                    gained_xp=0,
                    xp_percent=0,
                    new_level=1,
                )
            )
        else:
            needed = xp_required_for_next_level(existing.level)
            xp_percent = max(1, round((drop.gained_xp / needed) * 100)) if needed > 0 else 0
            result = apply_xp(existing.level, existing.xp, drop.gained_xp)
            update_owned_pokemon_progress(
                existing.pokemon_id,
                result.new_level,
                result.xp,
            )
            entries.append(
                OpenedPokemonEntry(
                    pokemon=drop.pokemon,
                    is_new=False,
                    gained_xp=drop.gained_xp,
                    xp_percent=xp_percent,
                    new_level=result.new_level,
                )
            )

    return entries


def use_bag_item(
    item: InventoryItem,
    parent: QWidget | None = None,
) -> QDialog | None:
    if is_pokeball(item):
        entries = _open_pokeball(item)
        window = GetPokemonsWindow(
            pokeball_name=item.item_name,
            entries=entries,
            parent=parent,
        )
        window.show()
        window.raise_()
        window.activateWindow()
        return window
    return None
