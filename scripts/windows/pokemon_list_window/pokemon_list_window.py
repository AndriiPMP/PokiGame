from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from aqt.qt import (
    QColor,
    QComboBox,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QIcon,
    QLabel,
    QMouseEvent,
    QPainter,
    QPen,
    QPixmap,
    QProgressBar,
    QScrollArea,
    Qt,
    QVBoxLayout,
    QWidget,
)

try:
    from ....database import (
        OwnedPokemon,
        get_all_pokemon,
        get_owned_pokemon,
        get_player,
        init_db,
    )
    from ...code import POKEMON_SORT_OPTIONS, SORT_BY_ATTACK, sort_owned_pokemon
except ImportError:
    from database import (
        OwnedPokemon,
        get_all_pokemon,
        get_owned_pokemon,
        get_player,
        init_db,
    )
    from scripts.code import POKEMON_SORT_OPTIONS, SORT_BY_ATTACK, sort_owned_pokemon
from ..pokemon_stats import PokemonStatsWindow

ADDON_ROOT = Path(__file__).resolve().parents[3]
ASSETS_DIR = ADDON_ROOT / "assets"
SPRITE_SIZE = 80
GRID_COLUMNS = 4


def _make_green_check_icon() -> QIcon:
    pixmap = QPixmap(16, 16)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor("#22c55e"), 2.4)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.drawLine(3, 8, 6, 12)
    painter.drawLine(6, 12, 13, 4)
    painter.end()
    return QIcon(pixmap)


class OwnedPokemonCard(QFrame):
    def __init__(
        self,
        pokemon: OwnedPokemon,
        on_click: Callable[[OwnedPokemon], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._pokemon = pokemon
        self._on_click = on_click
        self.setObjectName("ownedPokemonCard")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setFixedWidth(136)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(
            """
            QFrame#ownedPokemonCard {
                border: 2px solid rgba(128, 128, 128, 0.25);
                border-radius: 8px;
            }
            QFrame#ownedPokemonCard:hover {
                border: 2px solid #f5c518;
            }
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 10, 8, 10)
        layout.setSpacing(6)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        name_label = QLabel(pokemon.name, self)
        name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_label.setWordWrap(True)
        name_label.setStyleSheet("font-size: 13px; font-weight: bold;")
        layout.addWidget(name_label)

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

        hp_bar = QProgressBar(self)
        hp_bar.setRange(0, max(1, pokemon.max_hp))
        hp_bar.setValue(pokemon.hp)
        hp_bar.setTextVisible(False)
        hp_bar.setFixedHeight(8)
        hp_bar.setStyleSheet(
            """
            QProgressBar {
                border-left: 2px solid #9ca3af;
                border-right: 2px solid #9ca3af;
                border-top: 1px solid rgba(156, 163, 175, 0.35);
                border-bottom: 1px solid rgba(156, 163, 175, 0.35);
                border-radius: 0px;
                background-color: rgba(128, 128, 128, 0.15);
            }
            QProgressBar::chunk {
                background-color: #ef4444;
            }
            """
        )
        layout.addWidget(hp_bar)

        hp_label = QLabel(f"HP {pokemon.hp}/{pokemon.max_hp}", self)
        hp_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hp_label.setStyleSheet("font-size: 11px; color: gray;")
        layout.addWidget(hp_label)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._on_click(self._pokemon)
        super().mousePressEvent(event)


class PokemonListWindow(QDialog):
    def __init__(
        self,
        parent: QWidget | None = None,
        on_active_pokemon_changed: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("PokeDons — Мои покемоны")
        self.resize(630, 620)
        self._on_active_pokemon_changed = on_active_pokemon_changed
        self._stats_window: PokemonStatsWindow | None = None
        self._sort_mode: str = SORT_BY_ATTACK
        self._check_icon = _make_green_check_icon()

        init_db()
        self._setup_ui()
        self.refresh()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(8)

        self._counter_label = QLabel(self)
        self._counter_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._counter_label.setStyleSheet(
            """
            font-size: 14px;
            font-weight: bold;
            padding: 6px 12px;
            border: 1px solid rgba(128, 128, 128, 0.35);
            border-radius: 6px;
            """
        )
        top_row.addWidget(self._counter_label, stretch=1)

        self._sort_combo = QComboBox(self)
        self._sort_combo.setCursor(Qt.CursorShape.PointingHandCursor)
        self._sort_combo.setMinimumWidth(175)
        self._sort_combo.setStyleSheet("font-size: 13px; padding: 5px 8px;")
        for mode_key, label in POKEMON_SORT_OPTIONS:
            self._sort_combo.addItem(label, mode_key)
        self._sort_combo.setCurrentIndex(0)
        self._update_sort_icons()
        self._sort_combo.currentIndexChanged.connect(self._on_sort_changed)
        top_row.addWidget(self._sort_combo)

        layout.addLayout(top_row)

        self._empty_label = QLabel("У вас пока нет покемонов", self)
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_label.setStyleSheet("font-size: 18px; color: gray;")
        layout.addWidget(self._empty_label, stretch=1)

        self._scroll_area = QScrollArea(self)
        self._scroll_area.setWidgetResizable(True)

        self._grid_container = QWidget(self._scroll_area)
        self._grid_layout = QGridLayout(self._grid_container)
        self._grid_layout.setContentsMargins(6, 6, 6, 6)
        self._grid_layout.setSpacing(10)
        self._grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

        self._scroll_area.setWidget(self._grid_container)
        layout.addWidget(self._scroll_area, stretch=1)

    def _update_sort_icons(self) -> None:
        current_idx = self._sort_combo.currentIndex()
        for idx in range(self._sort_combo.count()):
            self._sort_combo.setItemIcon(
                idx,
                self._check_icon if idx == current_idx else QIcon(),
            )

    def _on_sort_changed(self, index: int) -> None:
        mode = self._sort_combo.itemData(index)
        if isinstance(mode, str):
            self._sort_mode = mode
        self._update_sort_icons()
        self.refresh()

    def _handle_active_selected(self, _pokemon: OwnedPokemon) -> None:
        self.refresh()
        if self._on_active_pokemon_changed is not None:
            self._on_active_pokemon_changed()

    def _open_pokemon_stats(self, pokemon: OwnedPokemon) -> None:
        self._stats_window = PokemonStatsWindow(
            pokemon,
            parent=self,
            on_select_active=self._handle_active_selected,
        )
        self._stats_window.show()
        self._stats_window.raise_()
        self._stats_window.activateWindow()

    def refresh(self) -> None:
        while self._grid_layout.count():
            child = self._grid_layout.takeAt(0)
            widget = child.widget()
            if widget is not None:
                widget.deleteLater()

        owned = sort_owned_pokemon(
            get_owned_pokemon(),
            sort_mode=self._sort_mode,
            active_pokemon_name=get_player().active_pokemon,
        )
        total = len(get_all_pokemon())
        self._counter_label.setText(f"В коллекции: {len(owned)} / {total}")

        has_any = bool(owned)
        self._scroll_area.setVisible(has_any)
        self._empty_label.setVisible(not has_any)

        for index, pokemon in enumerate(owned):
            row = index // GRID_COLUMNS
            col = index % GRID_COLUMNS
            card = OwnedPokemonCard(
                pokemon,
                self._open_pokemon_stats,
                self._grid_container,
            )
            self._grid_layout.addWidget(card, row, col)
