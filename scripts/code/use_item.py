from __future__ import annotations

from aqt.qt import QDialog, QMessageBox, QWidget

try:
    from ...database import (
        InventoryItem,
        add_owned_pokemon,
        add_owned_pokemon_ability,
        get_inventory_item,
        get_owned_pokemon_abilities,
        get_owned_pokemon_by_name,
        remove_inventory_item,
        update_owned_pokemon_ability_progress,
        update_owned_pokemon_buffs,
        update_owned_pokemon_progress,
    )
    from ..windows.choose_window import ChoosePokemonEntry, ChooseWindow
    from ..windows.get_pokemons import GetWindow, OpenedPokemonEntry
    from .evolution import apply_evolution_stone, get_evolution_candidates
    from .item_scripts.lucky_egg import consume_lucky_egg_use, has_lucky_egg
    from .item_scripts.passive_items import (
        CHOICE_SPECS_ITEM_NAME,
        CHOICE_SPECS_SKILL_XP_MULTIPLIER,
        get_timed_buff_remaining,
        set_timed_buff_remaining,
    )
    from .pokeball_drop import roll_pokeball_drops
    from .skill_xp_progression import apply_skill_xp, skill_xp_required_for_next_level
    from .tm_drop import roll_tm_skill_drop
    from .xp_progression import apply_xp, xp_required_for_next_level
except ImportError:
    from database import (
        InventoryItem,
        add_owned_pokemon,
        add_owned_pokemon_ability,
        get_inventory_item,
        get_owned_pokemon_abilities,
        get_owned_pokemon_by_name,
        remove_inventory_item,
        update_owned_pokemon_ability_progress,
        update_owned_pokemon_buffs,
        update_owned_pokemon_progress,
    )
    from scripts.code.evolution import apply_evolution_stone, get_evolution_candidates
    from scripts.code.item_scripts.lucky_egg import consume_lucky_egg_use, has_lucky_egg
    from scripts.code.item_scripts.passive_items import (
        CHOICE_SPECS_ITEM_NAME,
        CHOICE_SPECS_SKILL_XP_MULTIPLIER,
        get_timed_buff_remaining,
        set_timed_buff_remaining,
    )
    from scripts.code.pokeball_drop import roll_pokeball_drops
    from scripts.code.skill_xp_progression import apply_skill_xp, skill_xp_required_for_next_level
    from scripts.code.tm_drop import roll_tm_skill_drop
    from scripts.code.xp_progression import apply_xp, xp_required_for_next_level
    from scripts.windows.choose_window import ChoosePokemonEntry, ChooseWindow
    from scripts.windows.get_pokemons import GetWindow, OpenedPokemonEntry


def is_pokeball(item: InventoryItem) -> bool:
    return item.category == "pokeballs" or item.asset_path.startswith("pokeballs/")


def is_tm(item: InventoryItem) -> bool:
    return item.category == "tms" or item.asset_path.startswith("tms/")


def is_evolution_stone(item: InventoryItem) -> bool:
    return item.category == "stones" or item.asset_path.startswith("stones/")


def is_fruit(item: InventoryItem) -> bool:
    return item.category == "fruits"


def is_supplement(item: InventoryItem) -> bool:
    return item.category == "supplements"


def _open_pokeballs(
    item: InventoryItem,
    max_open_count: int = 1,
) -> tuple[int, list[OpenedPokemonEntry]]:
    """Open up to `max_open_count` pokeballs of `item`.

    - New Pokémon are added once, marked `NEW` without stacking XP even if rolled again,
      and placed first.
    - Already-owned repeat Pokémon stack their gained XP into a single entry.
    """
    opened_count = 0
    new_entries: dict[str, OpenedPokemonEntry] = {}
    repeat_entries: dict[str, OpenedPokemonEntry] = {}
    repeat_start_levels: dict[str, int] = {}
    repeat_used_egg: dict[str, bool] = {}

    for _ in range(max(0, max_open_count)):
        drops = roll_pokeball_drops(item.item_name)
        if not drops:
            break
        if not remove_inventory_item(item.item_name, 1):
            break
        opened_count += 1

        for drop in drops:
            poke_name = drop.pokemon.name
            # If this Pokémon was newly obtained during this opening, keep it just NEW (no XP).
            if poke_name in new_entries:
                continue

            existing = get_owned_pokemon_by_name(poke_name)
            if existing is None:
                add_owned_pokemon(poke_name)
                new_entries[poke_name] = OpenedPokemonEntry(
                    pokemon=drop.pokemon,
                    is_new=True,
                    gained_xp=0,
                    xp_percent=0,
                    new_level=1,
                )
            else:
                has_egg = has_lucky_egg(existing.buffs)
                result = apply_xp(
                    existing.level,
                    existing.xp,
                    drop.gained_xp,
                    buffs=existing.buffs,
                )
                update_owned_pokemon_progress(
                    existing.pokemon_id,
                    result.new_level,
                    result.xp,
                )
                if has_egg:
                    consume_lucky_egg_use(existing.pokemon_id, existing.buffs)

                if poke_name not in repeat_entries:
                    repeat_start_levels[poke_name] = existing.level
                    repeat_used_egg[poke_name] = has_egg
                    total_xp = drop.gained_xp
                else:
                    repeat_used_egg[poke_name] = repeat_used_egg[poke_name] or has_egg
                    total_xp = repeat_entries[poke_name].gained_xp + drop.gained_xp

                needed = xp_required_for_next_level(repeat_start_levels[poke_name])
                xp_percent = max(1, round((total_xp / needed) * 100)) if needed > 0 else 0
                badge_text = (
                    f"+{xp_percent}% XP ×1.5"
                    if xp_percent > 0 and repeat_used_egg[poke_name]
                    else ""
                )
                repeat_entries[poke_name] = OpenedPokemonEntry(
                    pokemon=drop.pokemon,
                    is_new=False,
                    gained_xp=total_xp,
                    xp_percent=xp_percent,
                    new_level=result.new_level,
                    badge_text=badge_text,
                )

    entries = [*new_entries.values(), *repeat_entries.values()]
    return opened_count, entries


def _open_pokeball(item: InventoryItem) -> list[OpenedPokemonEntry]:
    _opened_count, entries = _open_pokeballs(item, max_open_count=1)
    return entries


def _use_tm(item: InventoryItem) -> list[OpenedPokemonEntry]:
    drop = roll_tm_skill_drop(item.item_name)
    if drop is None:
        return []

    if not remove_inventory_item(item.item_name, 1):
        return []

    existing_abilities = {
        ab.ability_name: ab for ab in get_owned_pokemon_abilities(drop.owned_pokemon.id)
    }
    existing = existing_abilities.get(drop.ability_name)

    if existing is None:
        add_owned_pokemon_ability(
            drop.owned_pokemon.id,
            drop.ability_name,
            element=drop.element,
        )
        return [
            OpenedPokemonEntry(
                pokemon=drop.pokemon,
                is_new=True,
                gained_xp=0,
                xp_percent=0,
                new_level=1,
                subtitle=drop.ability_name,
                badge_text="NEW",
            )
        ]

    needed = skill_xp_required_for_next_level(existing.level)
    specs_left = get_timed_buff_remaining(drop.owned_pokemon.buffs, CHOICE_SPECS_ITEM_NAME)
    effective_skill_xp = (
        round(drop.gained_xp * CHOICE_SPECS_SKILL_XP_MULTIPLIER)
        if specs_left > 0
        else drop.gained_xp
    )
    result = apply_skill_xp(
        existing.level,
        existing.xp,
        effective_skill_xp,
        pokemon_level=drop.owned_pokemon.level,
    )
    update_owned_pokemon_ability_progress(
        drop.owned_pokemon.id,
        drop.ability_name,
        result.new_level,
        result.xp,
    )
    if specs_left > 0:
        updated_buffs = set_timed_buff_remaining(
            drop.owned_pokemon.buffs,
            CHOICE_SPECS_ITEM_NAME,
            specs_left - 1,
        )
        update_owned_pokemon_buffs(drop.owned_pokemon.pokemon_id, updated_buffs)

    xp_percent = max(1, round((drop.gained_xp / needed) * 100)) if needed > 0 else 0
    if needed > 0:
        badge_text = f"+{drop.gained_xp} XP ×1.5" if specs_left > 0 else f"+{drop.gained_xp} XP"
    else:
        badge_text = f"Lv. {result.new_level} MAX"
    return [
        OpenedPokemonEntry(
            pokemon=drop.pokemon,
            is_new=False,
            gained_xp=drop.gained_xp,
            xp_percent=xp_percent,
            new_level=result.new_level,
            subtitle=drop.ability_name,
            badge_text=badge_text,
        )
    ]


def use_pokeball_item(
    item: InventoryItem,
    parent: QWidget | None = None,
) -> QDialog:
    entries = _open_pokeball(item)
    window = GetWindow(
        pokeball_name=item.item_name,
        entries=entries,
        parent=parent,
    )
    window.show()
    window.raise_()
    window.activateWindow()
    return window


def use_all_pokeballs_item(
    item: InventoryItem,
    parent: QWidget | None = None,
) -> QDialog:
    inv_item = get_inventory_item(item.item_name)
    count = inv_item.quantity if inv_item is not None else item.quantity
    opened_count, entries = _open_pokeballs(item, max_open_count=count)
    label = f"{item.item_name} (×{opened_count})" if opened_count > 1 else item.item_name
    window = GetWindow(
        pokeball_name=label,
        entries=entries,
        parent=parent,
    )
    window.show()
    window.raise_()
    window.activateWindow()
    return window


def use_tm_item(
    item: InventoryItem,
    parent: QWidget | None = None,
) -> QDialog | None:
    entries = _use_tm(item)
    if not entries:
        QMessageBox.information(
            parent,
            item.item_name,
            "Нет доступных навыков",
            QMessageBox.StandardButton.Ok,
        )
        return None
    window = GetWindow(
        pokeball_name=item.item_name,
        entries=entries,
        parent=parent,
    )
    window.show()
    window.raise_()
    window.activateWindow()
    return window


def use_evolution_stone_item(
    item: InventoryItem,
    parent: QWidget | None = None,
) -> QDialog | None:
    candidates = get_evolution_candidates(item.item_name)
    if not candidates:
        QMessageBox.information(
            parent,
            item.item_name,
            "Нет доступных покемонов для эволюции",
            QMessageBox.StandardButton.Ok,
        )
        return None
    entries = [
        ChoosePokemonEntry(
            name=c.current_pokemon.name,
            asset_path=c.current_pokemon.asset_path,
            payload=c,
            tooltip=f"{c.current_pokemon.name} → {c.target_pokemon.name}",
        )
        for c in candidates
    ]

    def _on_select(entry: ChoosePokemonEntry) -> tuple[bool, str]:
        result = apply_evolution_stone(item, entry.payload)
        return result.success, result.message

    window = ChooseWindow(
        title=f"PokeDons — {item.item_name}",
        entries=entries,
        on_select=_on_select,
        empty_message="Нет доступных покемонов для эволюции",
        parent=parent,
    )
    window.show()
    window.raise_()
    window.activateWindow()
    return window


def use_bag_item(
    item: InventoryItem,
    parent: QWidget | None = None,
) -> QDialog | None:
    from .item_router import route_item_use

    return route_item_use(item, parent=parent)
