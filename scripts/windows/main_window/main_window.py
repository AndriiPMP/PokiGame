from __future__ import annotations

from pathlib import Path

from aqt.qt import (
    QHBoxLayout,
    QIcon,
    QLabel,
    QMainWindow,
    QPixmap,
    QPushButton,
    QSize,
    Qt,
    QVBoxLayout,
    QWidget,
)

try:
    from ....database import add_coins as db_add_coins
    from ....database import get_player, get_pokemon_by_name, init_db
    from ....database import set_coins as db_set_coins
except ImportError:
    from database import add_coins as db_add_coins
    from database import get_player, get_pokemon_by_name, init_db
    from database import set_coins as db_set_coins
from ..bag_window import BagWindow
from ..fight_window import FightWindow
from ..pokemon_list_window import PokemonListWindow
from ..shop_window import ShopWindow

ADDON_ROOT = Path(__file__).resolve().parents[3]
ASSETS_DIR = ADDON_ROOT / "assets"


class PokeDonsWindow(QMainWindow):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("PokeDons")
        self.resize(420, 500)
        self._pokemon_list_window: PokemonListWindow | None = None
        self._shop_window: ShopWindow | None = None
        self._bag_window: BagWindow | None = None
        self._fight_window: FightWindow | None = None
        init_db()
        self._player = get_player()

        self._setup_ui()

    def _setup_ui(self) -> None:
        central = QWidget(self)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(12, 12, 12, 12)

        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(0, 0, 0, 0)

        open_list_btn = QPushButton(central)
        open_list_btn.setToolTip("Список покемонов")
        open_list_btn.setFixedSize(44, 44)
        open_list_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        pokeball_path = ASSETS_DIR / "ui" / "pokeball.png"
        if pokeball_path.exists():
            icon_pixmap = QPixmap(str(pokeball_path)).scaled(
                32,
                32,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.FastTransformation,
            )
            open_list_btn.setIcon(QIcon(icon_pixmap))
            open_list_btn.setIconSize(QSize(32, 32))
        open_list_btn.clicked.connect(self.open_pokemon_list)
        top_bar.addWidget(open_list_btn)

        open_shop_btn = QPushButton(central)
        open_shop_btn.setToolTip("Магазин")
        open_shop_btn.setFixedSize(44, 44)
        open_shop_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        shop_path = ASSETS_DIR / "ui" / "shop.png"
        if shop_path.exists():
            shop_pixmap = QPixmap(str(shop_path)).scaled(
                32,
                32,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.FastTransformation,
            )
            open_shop_btn.setIcon(QIcon(shop_pixmap))
            open_shop_btn.setIconSize(QSize(32, 32))
        open_shop_btn.clicked.connect(self.open_shop)
        top_bar.addWidget(open_shop_btn)

        open_bag_btn = QPushButton(central)
        open_bag_btn.setToolTip("Рюкзак")
        open_bag_btn.setFixedSize(44, 44)
        open_bag_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        bag_path = ASSETS_DIR / "ui" / "bag.png"
        if bag_path.exists():
            bag_pixmap = QPixmap(str(bag_path)).scaled(
                32,
                32,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.FastTransformation,
            )
            open_bag_btn.setIcon(QIcon(bag_pixmap))
            open_bag_btn.setIconSize(QSize(32, 32))
        open_bag_btn.clicked.connect(self.open_bag)
        top_bar.addWidget(open_bag_btn)

        top_bar.addStretch()

        self._coins_label = QLabel(str(self._player.coins), central)
        self._coins_label.setStyleSheet("font-size: 18px; font-weight: bold;")
        top_bar.addWidget(self._coins_label)

        coin_icon_label = QLabel(central)
        coin_path = ASSETS_DIR / "ui" / "coin.png"
        if coin_path.exists():
            coin_pixmap = QPixmap(str(coin_path)).scaled(
                28,
                28,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.FastTransformation,
            )
            coin_icon_label.setPixmap(coin_pixmap)
        top_bar.addWidget(coin_icon_label)

        root_layout.addLayout(top_bar)

        content_layout = QVBoxLayout()
        content_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        content_layout.setSpacing(16)

        title = QLabel("PokeDons", central)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 24px; font-weight: bold;")
        content_layout.addWidget(title)

        self._sprite_label = QLabel(central)
        self._sprite_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._update_active_pokemon_sprite()
        content_layout.addWidget(self._sprite_label)

        battles_row = QHBoxLayout()
        battles_row.setContentsMargins(0, 0, 0, 0)
        battles_row.addStretch(1)

        self._battles_btn = QPushButton("Поединки", central)
        self._battles_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._battles_btn.setMinimumHeight(40)
        self._battles_btn.setStyleSheet("font-size: 15px; font-weight: bold;")
        self._battles_btn.clicked.connect(self._on_battles_clicked)
        battles_row.addWidget(self._battles_btn, stretch=3)

        battles_row.addStretch(1)
        content_layout.addLayout(battles_row)

        root_layout.addStretch()
        root_layout.addLayout(content_layout)
        root_layout.addStretch()

        self.setCentralWidget(central)

    def _update_active_pokemon_sprite(self) -> None:
        pokemon = get_pokemon_by_name(self._player.active_pokemon)
        if pokemon is not None:
            sprite_path = ASSETS_DIR / pokemon.asset_path
        else:
            sprite_path = ASSETS_DIR / "gen1" / "Pikachu.png"

        if sprite_path.exists():
            pixmap = QPixmap(str(sprite_path)).scaled(
                192,
                192,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.FastTransformation,
            )
            self._sprite_label.setPixmap(pixmap)
        else:
            self._sprite_label.setText("Спрайт не найден")

    def refresh_active_pokemon(self) -> None:
        self._player = get_player()
        self._update_active_pokemon_sprite()

    def refresh_coins(self) -> None:
        self._player = get_player()
        self._coins_label.setText(str(self._player.coins))

    def set_coins(self, amount: int) -> None:
        self._player.coins = db_set_coins(amount)
        self._coins_label.setText(str(self._player.coins))

    def add_coins(self, delta: int) -> None:
        self._player.coins = db_add_coins(delta)
        self._coins_label.setText(str(self._player.coins))

    def open_pokemon_list(self) -> None:
        if self._pokemon_list_window is None:
            self._pokemon_list_window = PokemonListWindow(
                self,
                on_active_pokemon_changed=self.refresh_active_pokemon,
            )
        else:
            self._pokemon_list_window.refresh()
        self._pokemon_list_window.show()
        self._pokemon_list_window.raise_()
        self._pokemon_list_window.activateWindow()

    def _on_shop_purchase(self) -> None:
        self.refresh_coins()
        if self._bag_window is not None:
            self._bag_window.refresh()

    def open_shop(self) -> None:
        if self._shop_window is None:
            self._shop_window = ShopWindow(self, on_purchase=self._on_shop_purchase)
        else:
            self._shop_window.refresh()
        self._shop_window.show()
        self._shop_window.raise_()
        self._shop_window.activateWindow()

    def _on_bag_item_used(self) -> None:
        if self._pokemon_list_window is not None:
            self._pokemon_list_window.refresh()

    def _on_battles_clicked(self) -> None:
        if self._fight_window is None:
            self._fight_window = FightWindow(self)
        else:
            self._fight_window.refresh()
        self._fight_window.show()
        self._fight_window.raise_()
        self._fight_window.activateWindow()

    def open_bag(self) -> None:
        if self._bag_window is None:
            self._bag_window = BagWindow(self, on_item_used=self._on_bag_item_used)
        else:
            self._bag_window.refresh()
        self._bag_window.show()
        self._bag_window.raise_()
        self._bag_window.activateWindow()
