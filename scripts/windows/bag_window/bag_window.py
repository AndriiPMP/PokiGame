from __future__ import annotations

from pathlib import Path

from aqt.qt import (
    QAbstractItemView,
    QAbstractListModel,
    QDialog,
    QIcon,
    QLabel,
    QListView,
    QModelIndex,
    QPixmap,
    QSize,
    Qt,
    QVBoxLayout,
    QWidget,
)

try:
    from ....database import InventoryItem, get_inventory, init_db
except ImportError:
    from database import InventoryItem, get_inventory, init_db

ADDON_ROOT = Path(__file__).resolve().parents[3]
ASSETS_DIR = ADDON_ROOT / "assets"
ITEM_ICON_SIZE = 72


class InventoryGridModel(QAbstractListModel):
    def __init__(
        self,
        items: list[InventoryItem],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._items = items
        self._icon_cache: dict[int, QIcon] = {}

    def set_items(self, items: list[InventoryItem]) -> None:
        self.beginResetModel()
        self._items = items
        self._icon_cache.clear()
        self.endResetModel()

    def rowCount(self, parent: QModelIndex | None = None) -> int:
        if parent is not None and parent.isValid():
            return 0
        return len(self._items)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None

        row = index.row()
        if row < 0 or row >= len(self._items):
            return None

        item = self._items[row]

        if role == Qt.ItemDataRole.DisplayRole:
            return f"{item.item_name}\nx{item.quantity}"

        if role == Qt.ItemDataRole.ToolTipRole:
            category = f" ({item.category})" if item.category else ""
            return f"{item.item_name}{category} — {item.quantity} шт."

        if role == Qt.ItemDataRole.DecorationRole:
            icon = self._icon_cache.get(row)
            if icon is None:
                pixmap = QPixmap()
                if item.asset_path:
                    sprite_path = ASSETS_DIR / item.asset_path
                    if sprite_path.exists():
                        pixmap = QPixmap(str(sprite_path))
                if not pixmap.isNull():
                    pixmap = pixmap.scaled(
                        ITEM_ICON_SIZE,
                        ITEM_ICON_SIZE,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.FastTransformation,
                    )
                icon = QIcon(pixmap)
                self._icon_cache[row] = icon
            return icon

        return None


class BagWindow(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("PokeDons — Рюкзак")
        self.resize(560, 560)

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

        self._list_view = QListView(self)
        self._list_view.setViewMode(QListView.ViewMode.IconMode)
        self._list_view.setResizeMode(QListView.ResizeMode.Adjust)
        self._list_view.setMovement(QListView.Movement.Static)
        self._list_view.setUniformItemSizes(True)
        self._list_view.setWrapping(True)
        self._list_view.setWordWrap(True)
        self._list_view.setIconSize(QSize(ITEM_ICON_SIZE, ITEM_ICON_SIZE))
        self._list_view.setGridSize(QSize(ITEM_ICON_SIZE + 36, ITEM_ICON_SIZE + 44))
        self._list_view.setSpacing(6)
        self._list_view.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)

        self._model = InventoryGridModel([], self)
        self._list_view.setModel(self._model)
        layout.addWidget(self._list_view)

    def refresh(self) -> None:
        items = get_inventory()
        self._model.set_items(items)
        has_any = bool(items)
        self._list_view.setVisible(has_any)
        self._empty_label.setVisible(not has_any)
