from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from aqt.qt import (
    QDialog,
    QFrame,
    QGridLayout,
    QLabel,
    QPixmap,
    QScrollArea,
    Qt,
    QVBoxLayout,
    QWidget,
)

try:
    from ....database import Pokemon
except ImportError:
    from database import Pokemon

ADDON_ROOT = Path(__file__).resolve().parents[3]
ASSETS_DIR = ADDON_ROOT / "assets"
SPRITE_SIZE = 80
GRID_COLUMNS = 4


@dataclass
class OpenedPokemonEntry:
    pokemon: Pokemon
    is_new: bool
    gained_xp: int = 0
    xp_percent: int = 0
    new_level: int = 1
    subtitle: str = ""
    badge_text: str = ""


class DroppedPokemonCard(QFrame):
    def __init__(
        self,
        entry: OpenedPokemonEntry,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._entry = entry
        self.setObjectName("droppedPokemonCard")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setFixedWidth(136)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        tooltip_parts = [entry.pokemon.name]
        if entry.pokemon.rarity:
            tooltip_parts.append(entry.pokemon.rarity)
        if entry.pokemon.element:
            tooltip_parts.append(entry.pokemon.element)
        self.setToolTip(" • ".join(tooltip_parts))

        self.setStyleSheet(
            """
            QFrame#droppedPokemonCard {
                border: 2px solid rgba(128, 128, 128, 0.25);
                border-radius: 8px;
            }
            QFrame#droppedPokemonCard:hover {
                border: 2px solid #f5c518;
            }
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 10, 8, 10)
        layout.setSpacing(6)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        if entry.badge_text:
            badge_text = entry.badge_text
            badge_style = (
                "font-size: 13px; font-weight: bold; color: #22c55e;"
                if entry.is_new
                else "font-size: 13px; font-weight: bold; color: #f5c518;"
            )
        elif entry.is_new:
            badge_text = "NEW"
            badge_style = "font-size: 13px; font-weight: bold; color: #22c55e;"
        elif entry.xp_percent > 0:
            badge_text = f"+{entry.xp_percent}% XP"
            badge_style = "font-size: 13px; font-weight: bold; color: #f5c518;"
        else:
            badge_text = f"Lv. {entry.new_level} MAX"
            badge_style = "font-size: 12px; font-weight: bold; color: gray;"

        badge_label = QLabel(badge_text, self)
        badge_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge_label.setStyleSheet(badge_style)
        layout.addWidget(badge_label)

        sprite_label = QLabel(self)
        sprite_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sprite_path = ASSETS_DIR / entry.pokemon.asset_path
        if sprite_path.exists():
            pixmap = QPixmap(str(sprite_path)).scaled(
                SPRITE_SIZE,
                SPRITE_SIZE,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.FastTransformation,
            )
            sprite_label.setPixmap(pixmap)
        layout.addWidget(sprite_label)

        bottom_text = entry.subtitle or entry.pokemon.name
        name_label = QLabel(bottom_text, self)
        name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_label.setWordWrap(True)
        name_label.setStyleSheet("font-size: 13px; font-weight: bold;")
        layout.addWidget(name_label)


class GetWindow(QDialog):
    def __init__(
        self,
        pokeball_name: str = "",
        entries: list[OpenedPokemonEntry] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._pokeball_name = pokeball_name
        self._entries = sorted(entries or [], key=lambda e: 0 if e.is_new else 1)
        self.setWindowTitle(
            f"PokeDons — {pokeball_name}" if pokeball_name else "PokeDons — Открытие покебола"
        )
        self.resize(620, 440)

        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        title = f"Открыт {self._pokeball_name}" if self._pokeball_name else "Открытие покебола"
        self._title_label = QLabel(title, self)
        self._title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._title_label.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(self._title_label)

        if not self._entries:
            empty_label = QLabel("Нет доступных покемонов для этого покебола", self)
            empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_label.setStyleSheet("font-size: 15px; color: gray;")
            layout.addWidget(empty_label, stretch=1)
            return

        scroll_area = QScrollArea(self)
        scroll_area.setWidgetResizable(True)

        container = QWidget(scroll_area)
        grid = QGridLayout(container)
        grid.setContentsMargins(6, 6, 6, 6)
        grid.setSpacing(10)
        grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

        for index, entry in enumerate(self._entries):
            row = index // GRID_COLUMNS
            col = index % GRID_COLUMNS
            grid.addWidget(DroppedPokemonCard(entry, container), row, col)

        scroll_area.setWidget(container)
        layout.addWidget(scroll_area, stretch=1)
