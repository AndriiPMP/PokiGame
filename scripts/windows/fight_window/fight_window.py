from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from aqt.qt import (
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QImage,
    QLabel,
    QMessageBox,
    QMouseEvent,
    QPixmap,
    QScrollArea,
    Qt,
    QVBoxLayout,
    QWidget,
)

try:
    from ....database import (
        Pokemon,
        get_all_pokemon,
        get_owned_pokemon_abilities,
        get_owned_pokemon_by_name,
        get_player,
        get_pokemon_by_name,
        init_db,
    )
    from ...code import (
        MAX_ACTIVE_SKILLS,
        FightResult,
        attack_pokemon,
        calculate_pokemon_power,
        has_negative_buff,
        skill_total_xp,
    )
except ImportError:
    from database import (
        Pokemon,
        get_all_pokemon,
        get_owned_pokemon_abilities,
        get_owned_pokemon_by_name,
        get_player,
        get_pokemon_by_name,
        init_db,
    )
    from scripts.code import (
        MAX_ACTIVE_SKILLS,
        FightResult,
        attack_pokemon,
        calculate_pokemon_power,
        has_negative_buff,
        skill_total_xp,
    )

ADDON_ROOT = Path(__file__).resolve().parents[3]
ASSETS_DIR = ADDON_ROOT / "assets"
SPRITE_SIZE = 72
REWARD_ICON_SIZE = 32
GRID_COLUMNS = 4
REWARD_COLUMNS = 3

RARITY_ORDER: tuple[str, ...] = (
    "Common",
    "Starter",
    "Pseudo-Legendary",
    "Ultra Beast",
    "Legendary",
    "Mythical",
)


def _make_divider(parent: QWidget) -> QFrame:
    line = QFrame(parent)
    line.setFixedHeight(1)
    line.setStyleSheet("background-color: rgba(156, 163, 175, 0.5); border: none;")
    return line


def _get_active_pokemon_fight_state() -> tuple[int, bool]:
    """Return `(attack_power, has_debuff)` for the player's active Pokémon."""
    player = get_player()
    owned = get_owned_pokemon_by_name(player.active_pokemon)
    if owned is None:
        return 0, False

    if has_negative_buff(owned.buffs):
        return 0, True

    catalog_poke = get_pokemon_by_name(owned.name)
    stage = catalog_poke.stage if catalog_poke is not None else 1

    ability_stats = {ab.ability_name: ab for ab in get_owned_pokemon_abilities(owned.id)}
    owned_abilities = [a.strip() for a in owned.ability.split(",") if a.strip()][:MAX_ACTIVE_SKILLS]
    skill_xps = [
        skill_total_xp(ability_stats[ab].level, ability_stats[ab].xp) if ab in ability_stats else 0
        for ab in owned_abilities
    ]
    attack = calculate_pokemon_power(owned.max_hp, skill_xps, stage=stage, buffs=owned.buffs)
    return attack, False


class FightPokemonCard(QFrame):
    def __init__(
        self,
        pokemon: Pokemon,
        can_fight: bool,
        on_click: Callable[[Pokemon], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._pokemon = pokemon
        self._can_fight = can_fight
        self._on_click = on_click
        self.setObjectName("fightPokemonCard")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setFixedWidth(136)

        if can_fight:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            self.setStyleSheet(
                """
                QFrame#fightPokemonCard {
                    border: 2px solid rgba(128, 128, 128, 0.25);
                    border-radius: 8px;
                }
                QFrame#fightPokemonCard:hover {
                    border: 2px solid #f5c518;
                }
                """
            )
        else:
            self.setEnabled(False)
            self.setStyleSheet(
                """
                QFrame#fightPokemonCard {
                    border: 2px solid rgba(128, 128, 128, 0.18);
                    border-radius: 8px;
                    background-color: rgba(128, 128, 128, 0.12);
                }
                """
            )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 10, 8, 10)
        layout.setSpacing(6)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        atk_label = QLabel(f"ATK. {int(pokemon.power)}", self)
        atk_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        atk_color = "#f97316" if can_fight else "#6b7280"
        atk_label.setStyleSheet(f"font-size: 12px; font-weight: bold; color: {atk_color};")
        layout.addWidget(atk_label)

        sprite_label = QLabel(self)
        sprite_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sprite_path = ASSETS_DIR / pokemon.asset_path
        if sprite_path.exists():
            pixmap = QPixmap(str(sprite_path)).scaled(
                SPRITE_SIZE,
                SPRITE_SIZE,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.FastTransformation,
            )
            if not can_fight:
                gray = pixmap.toImage().convertToFormat(QImage.Format.Format_Grayscale8)
                pixmap = QPixmap.fromImage(gray)
            sprite_label.setPixmap(pixmap)
        layout.addWidget(sprite_label)

        name_label = QLabel(pokemon.name, self)
        name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_label.setWordWrap(True)
        name_style = "font-size: 13px; font-weight: bold;"
        if not can_fight:
            name_style += " color: #6b7280;"
        name_label.setStyleSheet(name_style)
        layout.addWidget(name_label)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self._can_fight and event.button() == Qt.MouseButton.LeftButton:
            self._on_click(self._pokemon)
        super().mousePressEvent(event)


class FightWindow(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("PokeDons — Поединки")
        self.resize(630, 600)
        init_db()
        self._setup_ui()
        self.refresh()

    def _setup_ui(self) -> None:
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(12, 12, 12, 12)
        root_layout.setSpacing(10)

        self._scroll_area = QScrollArea(self)
        self._scroll_area.setWidgetResizable(True)

        self._sections_container = QWidget(self._scroll_area)
        self._sections_layout = QVBoxLayout(self._sections_container)
        self._sections_layout.setContentsMargins(6, 6, 6, 6)
        self._sections_layout.setSpacing(14)
        self._sections_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self._scroll_area.setWidget(self._sections_container)
        root_layout.addWidget(self._scroll_area, stretch=1)

        self._reward_panel = QFrame(self)
        self._reward_panel.setObjectName("fightRewardPanel")
        self._reward_panel.setStyleSheet(
            """
            QFrame#fightRewardPanel {
                border: 1px solid rgba(128, 128, 128, 0.35);
                border-radius: 8px;
            }
            """
        )
        reward_layout = QVBoxLayout(self._reward_panel)
        reward_layout.setContentsMargins(12, 10, 12, 10)
        reward_layout.setSpacing(8)

        self._reward_title = QLabel("", self._reward_panel)
        self._reward_title.setStyleSheet("font-size: 14px; font-weight: bold;")
        reward_layout.addWidget(self._reward_title)

        self._reward_items_layout = QGridLayout()
        self._reward_items_layout.setContentsMargins(0, 0, 0, 0)
        self._reward_items_layout.setSpacing(10)
        self._reward_items_layout.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        reward_layout.addLayout(self._reward_items_layout)

        self._reward_panel.hide()
        root_layout.addWidget(self._reward_panel)

    def _clear_layout(self, layout: QVBoxLayout) -> None:
        while layout.count():
            child = layout.takeAt(0)
            widget = child.widget()
            if widget is not None:
                widget.deleteLater()
            else:
                sub_layout = child.layout()
                if sub_layout is not None:
                    while sub_layout.count():
                        sub_item = sub_layout.takeAt(0)
                        sub_widget = sub_item.widget()
                        if sub_widget is not None:
                            sub_widget.deleteLater()

    def refresh(self) -> None:
        scroll_pos = self._scroll_area.verticalScrollBar().value()
        self._clear_layout(self._sections_layout)
        player_atk, has_debuff = _get_active_pokemon_fight_state()

        grouped: dict[str, list[Pokemon]] = {}
        for pokemon in get_all_pokemon():
            grouped.setdefault(pokemon.rarity, []).append(pokemon)

        ordered_rarities = [r for r in RARITY_ORDER if r in grouped]
        ordered_rarities.extend(r for r in sorted(grouped) if r not in RARITY_ORDER)

        for section_idx, rarity in enumerate(ordered_rarities):
            if section_idx > 0:
                self._sections_layout.addWidget(_make_divider(self._sections_container))

            header = QLabel(rarity, self._sections_container)
            header.setAlignment(Qt.AlignmentFlag.AlignCenter)
            header.setStyleSheet("font-size: 16px; font-weight: bold; padding: 4px 0px;")
            self._sections_layout.addWidget(header)

            grid = QGridLayout()
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setSpacing(10)
            grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

            sorted_pokes = sorted(grouped[rarity], key=lambda p: (p.power, p.name))
            for index, pokemon in enumerate(sorted_pokes):
                row = index // GRID_COLUMNS
                col = index % GRID_COLUMNS
                can_fight = not has_debuff and player_atk >= pokemon.power
                card = FightPokemonCard(
                    pokemon,
                    can_fight,
                    self._on_pokemon_clicked,
                    self._sections_container,
                )
                grid.addWidget(card, row, col)

            self._sections_layout.addLayout(grid)

        self._scroll_area.verticalScrollBar().setValue(scroll_pos)

    def _show_fight_rewards(self, result: FightResult) -> None:
        while self._reward_items_layout.count():
            child = self._reward_items_layout.takeAt(0)
            widget = child.widget()
            if widget is not None:
                widget.deleteLater()

        debuff_note = f" Наложен эффект: {result.debuff_applied}." if result.debuff_applied else ""
        if result.rewards:
            self._reward_title.setText(
                f"Победа над {result.pokemon_name}!{debuff_note} Добавлено в инвентарь:"
            )
            for idx, reward in enumerate(result.rewards):
                item_widget = QWidget(self._reward_panel)
                item_row = QHBoxLayout(item_widget)
                item_row.setContentsMargins(0, 0, 0, 0)
                item_row.setSpacing(6)

                icon_label = QLabel(item_widget)
                icon_label.setFixedSize(REWARD_ICON_SIZE, REWARD_ICON_SIZE)
                icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                icon_path = ASSETS_DIR / reward.asset_path
                if icon_path.exists():
                    pixmap = QPixmap(str(icon_path)).scaled(
                        REWARD_ICON_SIZE,
                        REWARD_ICON_SIZE,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.FastTransformation,
                    )
                    icon_label.setPixmap(pixmap)
                item_row.addWidget(icon_label)

                text_label = QLabel(f"{reward.item_name} ({reward.quantity})", item_widget)
                text_label.setStyleSheet("font-size: 13px; font-weight: bold;")
                item_row.addWidget(text_label)

                row = idx // REWARD_COLUMNS
                col = idx % REWARD_COLUMNS
                self._reward_items_layout.addWidget(item_widget, row, col)
        else:
            self._reward_title.setText(
                f"Победа над {result.pokemon_name}!{debuff_note} Награды не выпали."
            )

        self._reward_panel.show()

    def _on_pokemon_clicked(self, pokemon: Pokemon) -> None:
        result = attack_pokemon(pokemon)
        if not result.success:
            QMessageBox.information(
                self,
                "PokeDons — Поединки",
                result.error_message,
                QMessageBox.StandardButton.Ok,
            )
            return
        self._show_fight_rewards(result)
        self.refresh()
