from __future__ import annotations

from pathlib import Path

from aqt.qt import QLabel, QMainWindow, QPixmap, Qt, QVBoxLayout, QWidget

ADDON_ROOT = Path(__file__).resolve().parents[2]
ASSETS_DIR = ADDON_ROOT / "assets"


class PokeDonsWindow(QMainWindow):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("PokeDons")
        self.resize(420, 500)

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
        sprite_path = ASSETS_DIR / "gen1" / "0025.png"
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

        self.setCentralWidget(central)
