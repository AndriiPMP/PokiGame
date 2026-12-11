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

        self._grid_container = QWidget(self._scroll_area)
        self._grid_layout = QGridLayout(self._grid_container)
        self._grid_layout.setContentsMargins(6, 6, 6, 6)
        self._grid_layout.setSpacing(10)
        self._grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

        self._scroll_area.setWidget(self._grid_container)
        root_layout.addWidget(self._scroll_area)

    def refresh(self) -> None:
        while self._grid_layout.count():
            child = self._grid_layout.takeAt(0)
            widget = child.widget()
            if widget is not None:
                widget.deleteLater()

        pokemons = get_all_pokemon()
        for index, pokemon in enumerate(pokemons):
            row = index // GRID_COLUMNS
            col = index % GRID_COLUMNS
            card = FightPokemonCard(pokemon, self._on_pokemon_clicked, self._grid_container)
            self._grid_layout.addWidget(card, row, col)

    def _on_pokemon_clicked(self, pokemon: Pokemon) -> None:
        pass
