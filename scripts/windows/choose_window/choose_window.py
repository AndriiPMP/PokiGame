from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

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

ADDON_ROOT = Path(__file__).resolve().parents[3]
ASSETS_DIR = ADDON_ROOT / "assets"
SPRITE_SIZE = 72
GRID_COLUMNS = 4


@dataclass(frozen=True)
class ChoosePokemonEntry:
    name: str
    asset_path: str
    payload: Any
    tooltip: str = ""


class ChoosePokemonCard(QFrame):
    def __init__(
        self,
        entry: ChoosePokemonEntry,
        on_click: Callable[[ChoosePokemonEntry], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._entry = entry
        self._on_click = on_click
        self.setObjectName("choosePokemonCard")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setFixedWidth(124)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(
            """
            QFrame#choosePokemonCard {
                border: 2px solid rgba(128, 128, 128, 0.25);
                border-radius: 8px;
            }
            QFrame#choosePokemonCard:hover {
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
        sprite_path = ASSETS_DIR / entry.asset_path
        if sprite_path.exists():
            pixmap = QPixmap(str(sprite_path)).scaled(
                SPRITE_SIZE,
                SPRITE_SIZE,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.FastTransformation,
            )
            sprite_label.setPixmap(pixmap)
        layout.addWidget(sprite_label)

        name_label = QLabel(entry.name, self)
        name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_label.setWordWrap(True)
        name_label.setStyleSheet("font-size: 13px; font-weight: bold;")
        layout.addWidget(name_label)

        if entry.tooltip:
            self.setToolTip(entry.tooltip)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._on_click(self._entry)
        super().mousePressEvent(event)


class ChooseWindow(QDialog):
    def __init__(
        self,
        title: str = "PokeDons — Выбор",
        entries: list[ChoosePokemonEntry] | None = None,
        on_select: Callable[[ChoosePokemonEntry], tuple[bool, str] | None] | None = None,
        empty_message: str = "Нет доступных покемонов",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._entries = entries or []
        self._on_select = on_select
        self._empty_message = empty_message

        self.setWindowTitle(title)
        self.resize(560, 440)
        self._setup_ui()

    def _setup_ui(self) -> None:
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(16, 16, 16, 16)
        root_layout.setSpacing(12)

        if not self._entries:
            empty_label = QLabel(self._empty_message, self)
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

        for index, entry in enumerate(self._entries):
            row = index // GRID_COLUMNS
            col = index % GRID_COLUMNS
            card = ChoosePokemonCard(entry, self._on_pokemon_clicked, grid_container)
            grid_layout.addWidget(card, row, col)

        scroll_area.setWidget(grid_container)
        root_layout.addWidget(scroll_area)

    def _on_pokemon_clicked(self, entry: ChoosePokemonEntry) -> None:
        if self._on_select is None:
            self.accept()
            return

        outcome = self._on_select(entry)
        if outcome is None:
            self.accept()
            return

        success, message = outcome
        if message:
            QMessageBox.information(
                self,
                self.windowTitle(),
                message,
                QMessageBox.StandardButton.Ok,
            )
        if success:
            self.accept()
