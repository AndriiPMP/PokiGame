from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from aqt.qt import (
    QDialog,
    QEvent,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QIcon,
    QLabel,
    QMouseEvent,
    QObject,
    QPixmap,
    QPushButton,
    QScrollArea,
    QSize,
    Qt,
    QVBoxLayout,
    QWheelEvent,
    QWidget,
)

try:
    from ....database import ShopItem, get_coins, get_shop_items, init_db
    from ...code import buy_shop_item
except ImportError:
    from database import ShopItem, get_coins, get_shop_items, init_db
    from scripts.code import buy_shop_item

ADDON_ROOT = Path(__file__).resolve().parents[3]
ASSETS_DIR = ADDON_ROOT / "assets"
ITEM_SPRITE_SIZE = 64
COIN_ICON_SIZE = 16
CATEGORY_ICON_SIZE = 24
GRID_COLUMNS = 4

SHOP_CATEGORIES: list[tuple[str, str, str]] = [
    ("pokeballs", "Pokeballs", "pokeballs/Poke Ball.png"),
    ("items", "Friendship Items", "items/Pomeg Berry.png"),
    ("equipment", "Passive Items", "equipment/Amulet Coin.png"),
    ("medicine", "Medicine", "medicine/Potion.png"),
    ("stones", "Evolution Stones", "stones/Fire Stone.png"),
    ("battle_items", "Battle Items", "battle_items/X Attack.png"),
    ("tms", "TMs", "tms/TM Fire.png"),
]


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


DRAG_THRESHOLD_PX = 6


class DraggableCategoryBar(QScrollArea):
    """Horizontal category strip that scrolls by click-and-drag (or mouse wheel)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setFixedHeight(48)

        self._container = QWidget(self)
        self._layout = QHBoxLayout(self._container)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(8)
        self.setWidget(self._container)

        self._dragging = False
        self._drag_moved = False
        self._drag_start_x = 0
        self._scroll_start = 0

        self.viewport().installEventFilter(self)
        self._container.installEventFilter(self)

    def add_button(self, button: QPushButton) -> None:
        button.installEventFilter(self)
        self._layout.addWidget(button)

    def wheelEvent(self, event: QWheelEvent) -> None:
        delta = event.angleDelta().y() or event.angleDelta().x()
        bar = self.horizontalScrollBar()
        bar.setValue(bar.value() - delta)
        event.accept()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        etype = event.type()
        if etype == QEvent.Type.MouseButtonPress and isinstance(event, QMouseEvent):
            if event.button() == Qt.MouseButton.LeftButton:
                self._dragging = True
                self._drag_moved = False
                self._drag_start_x = int(event.globalPosition().x())
                self._scroll_start = self.horizontalScrollBar().value()
        elif etype == QEvent.Type.MouseMove and isinstance(event, QMouseEvent):
            if self._dragging:
                dx = int(event.globalPosition().x()) - self._drag_start_x
                if abs(dx) >= DRAG_THRESHOLD_PX:
                    self._drag_moved = True
                if self._drag_moved:
                    self.horizontalScrollBar().setValue(self._scroll_start - dx)
                    return True
        elif (
            etype == QEvent.Type.MouseButtonRelease
            and isinstance(event, QMouseEvent)
            and self._dragging
            and event.button() == Qt.MouseButton.LeftButton
        ):
            was_drag = self._drag_moved
            self._dragging = False
            self._drag_moved = False
            if was_drag:
                return True
        return super().eventFilter(watched, event)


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
        self._active_category = "pokeballs"
        self._category_buttons: dict[str, QPushButton] = {}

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

        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(0, 0, 0, 0)
        top_bar.setSpacing(10)

        coins_frame = QFrame(self)
        coins_frame.setObjectName("shopCoinsBadge")
        coins_frame.setFixedHeight(40)
        coins_frame.setStyleSheet(
            """
            QFrame#shopCoinsBadge {
                border: 2px solid rgba(128, 128, 128, 0.35);
                border-radius: 6px;
            }
            """
        )
        coins_layout = QHBoxLayout(coins_frame)
        coins_layout.setContentsMargins(10, 4, 10, 4)
        coins_layout.setSpacing(6)

        self._coins_label = QLabel(str(get_coins()), coins_frame)
        self._coins_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        coins_layout.addWidget(self._coins_label)

        if not self._coin_pixmap.isNull():
            coins_icon = QLabel(coins_frame)
            coins_icon.setPixmap(self._coin_pixmap)
            coins_layout.addWidget(coins_icon)

        top_bar.addWidget(coins_frame)

        divider = QFrame(self)
        divider.setFixedWidth(1)
        divider.setFixedHeight(32)
        divider.setStyleSheet("background-color: rgba(156, 163, 175, 0.5); border: none;")
        top_bar.addWidget(divider)

        self._category_bar = DraggableCategoryBar(self)
        for category_key, label, icon_rel_path in SHOP_CATEGORIES:
            btn = QPushButton(label, self._category_bar)
            btn.setCheckable(True)
            btn.setChecked(category_key == self._active_category)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(
                """
                QPushButton {
                    padding: 6px 12px;
                    font-size: 13px;
                    font-weight: bold;
                    border: 2px solid rgba(128, 128, 128, 0.35);
                    border-radius: 6px;
                }
                QPushButton:hover {
                    border: 2px solid #f5c518;
                }
                QPushButton:checked {
                    border: 2px solid #f5c518;
                    background-color: rgba(245, 197, 24, 0.18);
                }
                """
            )
            icon_path = ASSETS_DIR / icon_rel_path
            if icon_path.exists():
                icon_pixmap = QPixmap(str(icon_path)).scaled(
                    CATEGORY_ICON_SIZE,
                    CATEGORY_ICON_SIZE,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.FastTransformation,
                )
                btn.setIcon(QIcon(icon_pixmap))
                btn.setIconSize(QSize(CATEGORY_ICON_SIZE, CATEGORY_ICON_SIZE))
            btn.clicked.connect(lambda _checked=False, key=category_key: self._select_category(key))
            self._category_buttons[category_key] = btn
            self._category_bar.add_button(btn)
        top_bar.addWidget(self._category_bar, stretch=1)
        layout.addLayout(top_bar)

        self._scroll_area = QScrollArea(self)
        self._scroll_area.setWidgetResizable(True)

        self._grid_container = QWidget(self._scroll_area)
        self._grid_layout = QGridLayout(self._grid_container)
        self._grid_layout.setContentsMargins(6, 6, 6, 6)
        self._grid_layout.setSpacing(10)
        self._grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

        self._scroll_area.setWidget(self._grid_container)
        layout.addWidget(self._scroll_area, stretch=1)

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
        self._desc_title = QLabel("Нажмите на предмет, чтобы увидеть описание", self)
        self._desc_title.setStyleSheet("font-size: 14px; font-weight: bold;")
        text_col.addWidget(self._desc_title)

        self._desc_text = QLabel("", self)
        self._desc_text.setWordWrap(True)
        self._desc_text.setStyleSheet("font-size: 13px;")
        text_col.addWidget(self._desc_text)

        desc_layout.addLayout(text_col, stretch=1)
        layout.addWidget(self._desc_panel)

    def _select_category(self, category_key: str) -> None:
        self._active_category = category_key
        for key, btn in self._category_buttons.items():
            btn.setChecked(key == category_key)
        self._scroll_area.verticalScrollBar().setValue(0)
        self.refresh()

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
        self._coins_label.setText(str(result.remaining_coins))
        self._show_item_description(item)
        self._desc_text.setText(result.message)
        if result.success and self._on_purchase is not None:
            self._on_purchase()

    def refresh(self) -> None:
        self._coins_label.setText(str(get_coins()))
        while self._grid_layout.count():
            child = self._grid_layout.takeAt(0)
            widget = child.widget()
            if widget is not None:
                widget.deleteLater()

        prefix = f"{self._active_category}/"
        items = [item for item in get_shop_items() if item.asset_path.startswith(prefix)]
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
