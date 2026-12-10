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

from ..pokemon_list_window import PokemonListWindow

ADDON_ROOT = Path(__file__).resolve().parents[3]
ASSETS_DIR = ADDON_ROOT / "assets"


class PokeDonsWindow(QMainWindow):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("PokeDons")
        self.resize(420, 500)
        self._pokemon_list_window: PokemonListWindow | None = None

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
        top_bar.addStretch()
        root_layout.addLayout(top_bar)

        content_layout = QVBoxLayout()
        content_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        content_layout.setSpacing(16)

        title = QLabel("PokeDons", central)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 24px; font-weight: bold;")
        content_layout.addWidget(title)

        sprite_label = QLabel(central)
        sprite_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sprite_path = ASSETS_DIR / "gen1" / "Pikachu.png"
        if sprite_path.exists():
            pixmap = QPixmap(str(sprite_path)).scaled(
                192,
                192,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.FastTransformation,
            )
            sprite_label.setPixmap(pixmap)
        else:
            sprite_label.setText("Спрайт не найден")
        content_layout.addWidget(sprite_label)

        subtitle = QLabel("Окно PokeDons запущено вместе с Anki", central)
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        content_layout.addWidget(subtitle)

        root_layout.addStretch()
        root_layout.addLayout(content_layout)
        root_layout.addStretch()

        self.setCentralWidget(central)

    def open_pokemon_list(self) -> None:
        if self._pokemon_list_window is None:
            self._pokemon_list_window = PokemonListWindow(self)
        self._pokemon_list_window.show()
        self._pokemon_list_window.raise_()
        self._pokemon_list_window.activateWindow()
