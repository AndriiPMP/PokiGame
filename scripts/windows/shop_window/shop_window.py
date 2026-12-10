from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from aqt.qt import (
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMouseEvent,
    QPixmap,
    QPushButton,
    QScrollArea,
    Qt,
    QVBoxLayout,
    QWidget,
)

try:
    from ....database import ShopItem, get_shop_items, init_db
    from ...code import buy_shop_item
except ImportError:
    from database import ShopItem, get_shop_items, init_db
    from scripts.code import buy_shop_item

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
        on_select: Callable[[ShopItem], None],
        on_buy: Callable[[ShopItem], None],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._item = item
        self._on_select = on_select
        self._on_buy = on_buy
        self.setObjectName("shopItemCard")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setFixedWidth(136)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(
            """
            QFrame#shopItemCard {
                border: 2px solid rgba(128, 128, 128, 0.25);
                border-radius: 8px;
            }
            QFrame#shopItemCard:hover {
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

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._on_select(self._item)
        super().mousePressEvent(event)

    def _on_buy_clicked(self) -> None:
        self._on_buy(self._item)


class ShopWindow(QDialog):
    def __init__(
        self,
        parent: QWidget | None = None,
        on_purchase: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("PokeDons — Магазин")
        self.resize(630, 680)
        self._on_purchase = on_purchase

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
        layout.setSpacing(10)

        scroll_area = QScrollArea(self)
        scroll_area.setWidgetResizable(True)

        self._grid_container = QWidget(scroll_area)
        self._grid_layout = QGridLayout(self._grid_container)
        self._grid_layout.setContentsMargins(6, 6, 6, 6)
        self._grid_layout.setSpacing(10)
        self._grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

        scroll_area.setWidget(self._grid_container)
        layout.addWidget(scroll_area, stretch=1)

        self._desc_panel = QFrame(self)
        self._desc_panel.setObjectName("shopDescPanel")
        self._desc_panel.setStyleSheet(
            """
            QFrame#shopDescPanel {
                border: 1px solid rgba(128, 128, 128, 0.35);
                border-radius: 8px;
            }
            """
        )
        desc_layout = QHBoxLayout(self._desc_panel)
        desc_layout.setContentsMargins(12, 10, 12, 10)
        desc_layout.setSpacing(12)

        self._desc_icon = QLabel(self._desc_panel)
        self._desc_icon.setFixedSize(48, 48)
        self._desc_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc_layout.addWidget(self._desc_icon)

        text_col = QVBoxLayout()
        text_col.setSpacing(2)
        self._desc_title = QLabel("Нажмите на покебол, чтобы увидеть описание", self)
        self._desc_title.setStyleSheet("font-size: 14px; font-weight: bold;")
        text_col.addWidget(self._desc_title)

        self._desc_text = QLabel("", self)
        self._desc_text.setWordWrap(True)
        self._desc_text.setStyleSheet("font-size: 13px;")
        text_col.addWidget(self._desc_text)

        desc_layout.addLayout(text_col, stretch=1)
        layout.addWidget(self._desc_panel)

    def _show_item_description(self, item: ShopItem) -> None:
        self._desc_title.setText(item.name)
        self._desc_text.setText(item.description or "Описание отсутствует.")

        sprite_path = ASSETS_DIR / item.asset_path
        if sprite_path.exists():
            pixmap = QPixmap(str(sprite_path)).scaled(
                48,
                48,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.FastTransformation,
            )
            self._desc_icon.setPixmap(pixmap)
        else:
            self._desc_icon.clear()

    def _handle_buy(self, item: ShopItem) -> None:
        result = buy_shop_item(item)
        self._show_item_description(item)
        self._desc_text.setText(result.message)
        if result.success and self._on_purchase is not None:
            self._on_purchase()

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
            card = ShopItemCard(
                item,
                self._coin_pixmap,
                self._show_item_description,
                self._handle_buy,
                self._grid_container,
            )
            self._grid_layout.addWidget(card, row, col)
