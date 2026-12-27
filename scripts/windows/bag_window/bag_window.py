from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from aqt.qt import (
    QDialog,
    QFrame,
    QGridLayout,
    QLabel,
    QPixmap,
    QPushButton,
    QScrollArea,
    Qt,
    QVBoxLayout,
    QWidget,
)

try:
    from ....database import InventoryItem, get_inventory, init_db
    from ...code import is_pokeball, route_item_use, use_all_pokeballs_item
except ImportError:
    from database import InventoryItem, get_inventory, init_db
    from scripts.code import is_pokeball, route_item_use, use_all_pokeballs_item

ADDON_ROOT = Path(__file__).resolve().parents[3]
ASSETS_DIR = ADDON_ROOT / "assets"
ITEM_SPRITE_SIZE = 64
GRID_COLUMNS = 4


class BagItemCard(QFrame):
    def __init__(
        self,
        item: InventoryItem,
        on_use: Callable[[InventoryItem], None],
        on_use_all: Callable[[InventoryItem], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._item = item
        self._on_use = on_use
        self._on_use_all = on_use_all
        self.setObjectName("bagItemCard")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setFixedWidth(136)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(
            """
            QFrame#bagItemCard {
                border: 2px solid rgba(128, 128, 128, 0.25);
                border-radius: 8px;
            }
            QFrame#bagItemCard:hover {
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
        if item.asset_path:
            sprite_path = ASSETS_DIR / item.asset_path
            if sprite_path.exists():
                pixmap = QPixmap(str(sprite_path)).scaled(
                    ITEM_SPRITE_SIZE,
                    ITEM_SPRITE_SIZE,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.FastTransformation,
                )
                sprite_label.setPixmap(pixmap)
        layout.addWidget(sprite_label)

        name_label = QLabel(f"{item.item_name} ({item.quantity})", self)
        name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_label.setWordWrap(True)
        name_label.setStyleSheet("font-size: 13px; font-weight: bold;")
        layout.addWidget(name_label)

        use_btn = QPushButton("Использовать", self)
        use_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        use_btn.clicked.connect(self._on_use_clicked)
        layout.addWidget(use_btn)

        if self._on_use_all is not None and is_pokeball(item):
            use_all_btn = QPushButton("Все", self)
            use_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            use_all_btn.clicked.connect(self._on_use_all_clicked)
            layout.addWidget(use_all_btn)

    def _on_use_clicked(self) -> None:
        self._on_use(self._item)

    def _on_use_all_clicked(self) -> None:
        if self._on_use_all is not None:
            self._on_use_all(self._item)


class BagWindow(QDialog):
    def __init__(
        self,
        parent: QWidget | None = None,
        on_item_used: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("PokeDons — Рюкзак")
        self.resize(630, 600)
        self._on_item_used = on_item_used
        self._active_child_window: QDialog | None = None

        init_db()
        self._setup_ui()
        self.refresh()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)

        self._empty_label = QLabel("Рюкзак пуст", self)
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_label.setStyleSheet("font-size: 18px; color: gray;")
        layout.addWidget(self._empty_label)

        self._scroll_area = QScrollArea(self)
        self._scroll_area.setWidgetResizable(True)

        self._grid_container = QWidget(self._scroll_area)
        self._grid_layout = QGridLayout(self._grid_container)
        self._grid_layout.setContentsMargins(6, 6, 6, 6)
        self._grid_layout.setSpacing(10)
        self._grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

        self._scroll_area.setWidget(self._grid_container)
        layout.addWidget(self._scroll_area)

    def _handle_use(self, item: InventoryItem) -> None:
        window = route_item_use(item, parent=self)
        if window is not None:
            self._active_child_window = window
            window.accepted.connect(self._on_child_accepted)
        self.refresh()
        if self._on_item_used is not None:
            self._on_item_used()

    def _handle_use_all(self, item: InventoryItem) -> None:
        if not is_pokeball(item):
            return
        window = use_all_pokeballs_item(item, parent=self)
        self._active_child_window = window
        window.accepted.connect(self._on_child_accepted)
        self.refresh()
        if self._on_item_used is not None:
            self._on_item_used()

    def _on_child_accepted(self) -> None:
        self.refresh()
        if self._on_item_used is not None:
            self._on_item_used()

    def refresh(self) -> None:
        while self._grid_layout.count():
            child = self._grid_layout.takeAt(0)
            widget = child.widget()
            if widget is not None:
                widget.deleteLater()

        items = get_inventory()
        has_any = bool(items)
        self._scroll_area.setVisible(has_any)
        self._empty_label.setVisible(not has_any)

        for index, item in enumerate(items):
            row = index // GRID_COLUMNS
            col = index % GRID_COLUMNS
            card = BagItemCard(
                item,
                self._handle_use,
                self._handle_use_all,
                self._grid_container,
            )
            self._grid_layout.addWidget(card, row, col)
