from __future__ import annotations

from pathlib import Path

from aqt.qt import (
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPixmap,
    QPushButton,
    QScrollArea,
    Qt,
    QVBoxLayout,
    QWidget,
)

try:
    from ....database import ShopItem, get_shop_items, init_db
except ImportError:
    from database import ShopItem, get_shop_items, init_db

ADDON_ROOT = Path(__file__).resolve().parents[3]
ASSETS_DIR = ADDON_ROOT / "assets"
ITEM_SPRITE_SIZE = 64
COIN_ICON_SIZE = 16
GRID_COLUMNS = 4


class ShopItemCard(QFrame):
    def __init__(
        self,
        item: ShopItem,
        coin_pixmap: QPixmap,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._item = item
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setFixedWidth(136)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 10, 8, 10)
        layout.setSpacing(6)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        sprite_label = QLabel(self)
        sprite_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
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

        name_label = QLabel(item.name, self)
        name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_label.setWordWrap(True)
        name_label.setStyleSheet("font-size: 13px; font-weight: bold;")
        layout.addWidget(name_label)

        price_row = QHBoxLayout()
        price_row.setContentsMargins(0, 0, 0, 0)
        price_row.setSpacing(4)
        price_row.setAlignment(Qt.AlignmentFlag.AlignCenter)

        price_text = str(item.price) if item.price is not None else "—"
        price_label = QLabel(price_text, self)
        price_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        price_row.addWidget(price_label)

        if not coin_pixmap.isNull():
            coin_label = QLabel(self)
            coin_label.setPixmap(coin_pixmap)
            price_row.addWidget(coin_label)

        layout.addLayout(price_row)

        buy_btn = QPushButton("Купить", self)
        buy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        buy_btn.clicked.connect(self._on_buy_clicked)
        layout.addWidget(buy_btn)

    def _on_buy_clicked(self) -> None:
        pass


class ShopWindow(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("PokeDons — Магазин")
        self.resize(620, 620)

        init_db()
        self._coin_pixmap = self._load_coin_pixmap()
        self._setup_ui()
        self.refresh()

    @staticmethod
    def _load_coin_pixmap() -> QPixmap:
        coin_path = ASSETS_DIR / "ui" / "coin.png"
        if not coin_path.exists():
            return QPixmap()
        return QPixmap(str(coin_path)).scaled(
            COIN_ICON_SIZE,
            COIN_ICON_SIZE,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.FastTransformation,
        )

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)

        scroll_area = QScrollArea(self)
        scroll_area.setWidgetResizable(True)

        self._grid_container = QWidget(scroll_area)
        self._grid_layout = QGridLayout(self._grid_container)
        self._grid_layout.setContentsMargins(6, 6, 6, 6)
        self._grid_layout.setSpacing(10)
        self._grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

        scroll_area.setWidget(self._grid_container)
        layout.addWidget(scroll_area)

    def refresh(self) -> None:
        while self._grid_layout.count():
            child = self._grid_layout.takeAt(0)
            widget = child.widget()
            if widget is not None:
                widget.deleteLater()

        items = get_shop_items()
        for index, item in enumerate(items):
            row = index // GRID_COLUMNS
            col = index % GRID_COLUMNS
            card = ShopItemCard(item, self._coin_pixmap, self._grid_container)
            self._grid_layout.addWidget(card, row, col)
