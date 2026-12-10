from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from aqt.qt import (
    QDialog,
    QFrame,
    QGridLayout,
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
        InventoryItem,
        evolve_owned_pokemon,
        has_pokemon,
        remove_inventory_item,
    )
    from ...code.evolution import EvolutionCandidate, get_evolution_candidates
except ImportError:
    from database import (
        InventoryItem,
        evolve_owned_pokemon,
        has_pokemon,
        remove_inventory_item,
    )
    from scripts.code.evolution import EvolutionCandidate, get_evolution_candidates

ADDON_ROOT = Path(__file__).resolve().parents[3]
ASSETS_DIR = ADDON_ROOT / "assets"
SPRITE_SIZE = 72
GRID_COLUMNS = 4


class EvolutionPokemonCard(QFrame):
    def __init__(
        self,
        candidate: EvolutionCandidate,
        on_click: Callable[[EvolutionCandidate], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._candidate = candidate
        self._on_click = on_click
        self.setObjectName("evolutionPokemonCard")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setFixedWidth(124)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(
            """
            QFrame#evolutionPokemonCard {
                border: 2px solid rgba(128, 128, 128, 0.25);
                border-radius: 8px;
            }
            QFrame#evolutionPokemonCard:hover {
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
        sprite_path = ASSETS_DIR / candidate.current_pokemon.asset_path
        if sprite_path.exists():
            pixmap = QPixmap(str(sprite_path)).scaled(
                SPRITE_SIZE,
                SPRITE_SIZE,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.FastTransformation,
            )
            sprite_label.setPixmap(pixmap)
        layout.addWidget(sprite_label)

        name_label = QLabel(candidate.current_pokemon.name, self)
        name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_label.setWordWrap(True)
        name_label.setStyleSheet("font-size: 13px; font-weight: bold;")
        layout.addWidget(name_label)

        self.setToolTip(f"{candidate.current_pokemon.name} → {candidate.target_pokemon.name}")

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._on_click(self._candidate)
        super().mousePressEvent(event)


class ChooseWindow(QDialog):
    def __init__(
        self,
        item: InventoryItem | None = None,
        candidates: list[EvolutionCandidate] | None = None,
        parent: QWidget | None = None,
        on_evolved: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self._item = item
        self._on_evolved = on_evolved
        if candidates is not None:
            self._candidates = candidates
        elif item is not None:
            self._candidates = get_evolution_candidates(item.item_name)
        else:
            self._candidates = []

        title = f"PokeDons — {item.item_name}" if item is not None else "PokeDons — Выбор"
        self.setWindowTitle(title)
        self.resize(560, 440)
        self._setup_ui()

    def _setup_ui(self) -> None:
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(16, 16, 16, 16)
        root_layout.setSpacing(12)

        if not self._candidates:
            empty_label = QLabel("Нет доступных покемонов для эволюции", self)
            empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_label.setStyleSheet("font-size: 16px; color: gray;")
            root_layout.addWidget(empty_label)
            return

        scroll_area = QScrollArea(self)
        scroll_area.setWidgetResizable(True)

        grid_container = QWidget(scroll_area)
        grid_layout = QGridLayout(grid_container)
        grid_layout.setContentsMargins(6, 6, 6, 6)
        grid_layout.setSpacing(10)
        grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

        for index, candidate in enumerate(self._candidates):
            row = index // GRID_COLUMNS
            col = index % GRID_COLUMNS
            card = EvolutionPokemonCard(candidate, self._on_pokemon_clicked, grid_container)
            grid_layout.addWidget(card, row, col)

        scroll_area.setWidget(grid_container)
        root_layout.addWidget(scroll_area)

    def _on_pokemon_clicked(self, candidate: EvolutionCandidate) -> None:
        title = self._item.item_name if self._item is not None else "Эволюция"
        if has_pokemon(candidate.target_pokemon.name):
            QMessageBox.information(
                self,
                title,
                "Данный покемон уже имеется",
                QMessageBox.StandardButton.Ok,
            )
            return

        if self._item is not None and not remove_inventory_item(self._item.item_name, 1):
            return

        if not evolve_owned_pokemon(
            candidate.owned_pokemon.id,
            candidate.target_pokemon.name,
        ):
            return

        if self._on_evolved is not None:
            self._on_evolved()
        self.accept()
