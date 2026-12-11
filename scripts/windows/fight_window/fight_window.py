from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from aqt.qt import (
    QDialog,
    QFrame,
    QGridLayout,
    QLabel,
    QMouseEvent,
    QPixmap,
    QScrollArea,
    Qt,
    QVBoxLayout,
    QWidget,
)

try:
    from ....database import Pokemon, get_all_pokemon, init_db
except ImportError:
    from database import Pokemon, get_all_pokemon, init_db

ADDON_ROOT = Path(__file__).resolve().parents[3]
ASSETS_DIR = ADDON_ROOT / "assets"
SPRITE_SIZE = 72
GRID_COLUMNS = 4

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


class FightPokemonCard(QFrame):
    def __init__(
        self,
        pokemon: Pokemon,
        on_click: Callable[[Pokemon], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._pokemon = pokemon
        self._on_click = on_click
        self.setObjectName("fightPokemonCard")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setFixedWidth(136)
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

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 10, 8, 10)
        layout.setSpacing(6)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        atk_label = QLabel(f"ATK. {pokemon.power}", self)
        atk_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        atk_label.setStyleSheet("font-size: 12px; font-weight: bold; color: #f97316;")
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
            sprite_label.setPixmap(pixmap)
        layout.addWidget(sprite_label)

        name_label = QLabel(pokemon.name, self)
        name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_label.setWordWrap(True)
        name_label.setStyleSheet("font-size: 13px; font-weight: bold;")
        layout.addWidget(name_label)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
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

        self._scroll_area = QScrollArea(self)
        self._scroll_area.setWidgetResizable(True)

        self._sections_container = QWidget(self._scroll_area)
        self._sections_layout = QVBoxLayout(self._sections_container)
        self._sections_layout.setContentsMargins(6, 6, 6, 6)
        self._sections_layout.setSpacing(14)
        self._sections_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self._scroll_area.setWidget(self._sections_container)
        root_layout.addWidget(self._scroll_area)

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
        self._clear_layout(self._sections_layout)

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
                card = FightPokemonCard(
                    pokemon,
                    self._on_pokemon_clicked,
                    self._sections_container,
                )
                grid.addWidget(card, row, col)

            self._sections_layout.addLayout(grid)

    def _on_pokemon_clicked(self, pokemon: Pokemon) -> None:
        pass
