from __future__ import annotations

from pathlib import Path

from aqt.qt import QLabel, QMainWindow, QPixmap, QPushButton, Qt, QVBoxLayout, QWidget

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
        layout = QVBoxLayout(central)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(16)

        title = QLabel("PokeDons", central)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 24px; font-weight: bold;")
        layout.addWidget(title)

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
        layout.addWidget(sprite_label)

        subtitle = QLabel("Окно PokeDons запущено вместе с Anki", central)
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtitle)

        open_list_btn = QPushButton("Список покемонов", central)
        open_list_btn.clicked.connect(self.open_pokemon_list)
        layout.addWidget(open_list_btn)

        self.setCentralWidget(central)

    def open_pokemon_list(self) -> None:
        if self._pokemon_list_window is None:
            self._pokemon_list_window = PokemonListWindow(self)
        self._pokemon_list_window.show()
        self._pokemon_list_window.raise_()
        self._pokemon_list_window.activateWindow()
