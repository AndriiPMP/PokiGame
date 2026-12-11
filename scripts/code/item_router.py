from __future__ import annotations

from collections.abc import Callable

from aqt.qt import QDialog, QMessageBox, QWidget

try:
    from ...database import InventoryItem, OwnedPokemon, get_item_category
    from ..windows.choose_window import ChoosePokemonEntry, ChooseWindow
    from .item_scripts import (
        AMULET_COIN_ITEM_NAME,
        EXP_SHARE_ITEM_NAME,
        LIFE_ORB_ITEM_NAME,
        LUCKY_EGG_ITEM_NAME,
        PASSIVE_ITEM_SPECS,
        QUICK_CLAW_ITEM_NAME,
        SHELL_BELL_ITEM_NAME,
        SOOTHE_BELL_ITEM_NAME,
        get_battle_item_candidates,
        get_exp_share_candidates,
        get_exp_share_source,
        get_fruit_candidates,
        get_medicine_candidates,
        get_rare_candy_candidates,
        get_supplement_candidates,
        use_amulet_coin,
        use_battle_item,
        use_exp_share,
        use_friendship_fruit,
        use_life_orb,
        use_lucky_egg,
        use_medicine,
        use_passive_item,
        use_quick_claw,
        use_rare_candy,
        use_shell_bell,
        use_soothe_bell,
        use_supplement,
    )
    from .use_item import use_evolution_stone_item, use_pokeball_item, use_tm_item
except ImportError:
    from database import InventoryItem, OwnedPokemon, get_item_category
    from scripts.code.item_scripts import (
        AMULET_COIN_ITEM_NAME,
        EXP_SHARE_ITEM_NAME,
        LIFE_ORB_ITEM_NAME,
        LUCKY_EGG_ITEM_NAME,
        PASSIVE_ITEM_SPECS,
        QUICK_CLAW_ITEM_NAME,
        SHELL_BELL_ITEM_NAME,
        SOOTHE_BELL_ITEM_NAME,
        get_battle_item_candidates,
        get_exp_share_candidates,
        get_exp_share_source,
        get_fruit_candidates,
        get_medicine_candidates,
        get_rare_candy_candidates,
        get_supplement_candidates,
        use_amulet_coin,
        use_battle_item,
        use_exp_share,
        use_friendship_fruit,
        use_life_orb,
        use_lucky_egg,
        use_medicine,
        use_passive_item,
        use_quick_claw,
        use_rare_candy,
        use_shell_bell,
        use_soothe_bell,
        use_supplement,
    )
    from scripts.code.use_item import use_evolution_stone_item, use_pokeball_item, use_tm_item
    from scripts.windows.choose_window import ChoosePokemonEntry, ChooseWindow


def _open_choose_for_owned(
    item: InventoryItem,
    candidates: list[OwnedPokemon],
    empty_message: str,
    apply_fn: Callable[[OwnedPokemon], tuple[bool, str]],
    tooltip_fn: Callable[[OwnedPokemon], str] | None = None,
    parent: QWidget | None = None,
) -> QDialog | None:
    if not candidates:
        QMessageBox.information(
            parent,
            item.item_name,
            empty_message,
            QMessageBox.StandardButton.Ok,
        )
        return None

    entries = [
        ChoosePokemonEntry(
            name=owned.name,
            asset_path=owned.asset_path,
            payload=owned,
            tooltip=tooltip_fn(owned) if tooltip_fn is not None else "",
        )
        for owned in candidates
    ]

    def _on_select(entry: ChoosePokemonEntry) -> tuple[bool, str]:
        return apply_fn(entry.payload)

    window = ChooseWindow(
        title=f"PokeDons — {item.item_name}",
        entries=entries,
        on_select=_on_select,
        empty_message=empty_message,
        parent=parent,
    )
    window.show()
    window.raise_()
    window.activateWindow()
    return window


def route_item_use(
    item: InventoryItem,
    parent: QWidget | None = None,
) -> QDialog | None:
    """Route an inventory item use action to the appropriate handler by category."""
    category = item.category or get_item_category(item.item_name, item.asset_path)

    match category:
        case "pokeballs":
            return use_pokeball_item(item, parent=parent)
        case "tms":
            return use_tm_item(item, parent=parent)
        case "stones":
            return use_evolution_stone_item(item, parent=parent)
        case "fruits":
            return _open_choose_for_owned(
                item=item,
                candidates=get_fruit_candidates(),
                empty_message="Нет доступных покемонов (у всех максимальный уровень дружбы)",
                apply_fn=lambda owned: (
                    (res := use_friendship_fruit(item, target_pokemon=owned)).success,
                    res.message,
                ),
                tooltip_fn=lambda owned: f"Дружба: {owned.friendship_level}/25",
                parent=parent,
            )
        case "supplements":
            return _open_choose_for_owned(
                item=item,
                candidates=get_supplement_candidates(item.item_name),
                empty_message="Нет доступных покемонов (баф уже применён ко всем)",
                apply_fn=lambda owned: (
                    (res := use_supplement(item, target_pokemon=owned)).success,
                    res.message,
                ),
                tooltip_fn=lambda owned: f"Дружба: {owned.friendship_level}/25",
                parent=parent,
            )
        case "rare_candy":
            return _open_choose_for_owned(
                item=item,
                candidates=get_rare_candy_candidates(item.item_name),
                empty_message="Нет доступных покемонов для применения Rare Candy",
                apply_fn=lambda owned: (
                    (res := use_rare_candy(item, target_pokemon=owned)).success,
                    res.message,
                ),
                tooltip_fn=lambda owned: (
                    f"Ур. {owned.level} → {owned.level + 1} (нужно {owned.level} шт.)"
                ),
                parent=parent,
            )
        case "equipment":
            if item.item_name == AMULET_COIN_ITEM_NAME:
                result = use_amulet_coin(item)
                QMessageBox.information(
                    parent,
                    item.item_name,
                    result.message,
                    QMessageBox.StandardButton.Ok,
                )
            elif item.item_name == LUCKY_EGG_ITEM_NAME:
                result = use_lucky_egg(item)
                QMessageBox.information(
                    parent,
                    item.item_name,
                    result.message,
                    QMessageBox.StandardButton.Ok,
                )
            elif item.item_name == LIFE_ORB_ITEM_NAME:
                result = use_life_orb(item)
                QMessageBox.information(
                    parent,
                    item.item_name,
                    result.message,
                    QMessageBox.StandardButton.Ok,
                )
            elif item.item_name == SOOTHE_BELL_ITEM_NAME:
                result = use_soothe_bell(item)
                QMessageBox.information(
                    parent,
                    item.item_name,
                    result.message,
                    QMessageBox.StandardButton.Ok,
                )
            elif item.item_name == SHELL_BELL_ITEM_NAME:
                result = use_shell_bell(item)
                QMessageBox.information(
                    parent,
                    item.item_name,
                    result.message,
                    QMessageBox.StandardButton.Ok,
                )
            elif item.item_name == QUICK_CLAW_ITEM_NAME:
                result = use_quick_claw(item)
                QMessageBox.information(
                    parent,
                    item.item_name,
                    result.message,
                    QMessageBox.StandardButton.Ok,
                )
            elif item.item_name in PASSIVE_ITEM_SPECS:
                result = use_passive_item(item)
                QMessageBox.information(
                    parent,
                    item.item_name,
                    result.message,
                    QMessageBox.StandardButton.Ok,
                )
            elif item.item_name == EXP_SHARE_ITEM_NAME:
                source = get_exp_share_source()
                if source is None:
                    QMessageBox.information(
                        parent,
                        item.item_name,
                        "Нельзя применить к этому покемону: недостаточно опыта.",
                        QMessageBox.StandardButton.Ok,
                    )
                    return None
                return _open_choose_for_owned(
                    item=item,
                    candidates=get_exp_share_candidates(),
                    empty_message="Нет подходящих покемонов для переноса опыта",
                    apply_fn=lambda owned: (
                        (res := use_exp_share(item, target_pokemon=owned)).success,
                        res.message,
                    ),
                    tooltip_fn=lambda owned: f"Ур. {owned.level} (+{source.xp} XP)",
                    parent=parent,
                )
            return None
        case "medicine":
            return _open_choose_for_owned(
                item=item,
                candidates=get_medicine_candidates(item.item_name),
                empty_message="Нет покемонов, нуждающихся в этом лекарстве",
                apply_fn=lambda owned: (
                    (res := use_medicine(item, target_pokemon=owned)).success,
                    res.message,
                ),
                tooltip_fn=lambda owned: f"HP: {owned.hp}/{owned.max_hp}",
                parent=parent,
            )
        case "battle_items":
            return _open_choose_for_owned(
                item=item,
                candidates=get_battle_item_candidates(item.item_name),
                empty_message="Нет доступных покемонов (баф уже применён ко всем)",
                apply_fn=lambda owned: (
                    (res := use_battle_item(item, target_pokemon=owned)).success,
                    res.message,
                ),
                parent=parent,
            )
        case _:
            return None
