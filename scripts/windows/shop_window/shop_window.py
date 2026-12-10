from __future__ import annotations

from aqt.qt import QDialog, QLabel, Qt, QVBoxLayout, QWidget


class ShopWindow(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("PokeDons — Магазин")
        self.resize(520, 600)

        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        placeholder = QLabel("Магазин", self)
        placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        placeholder.setStyleSheet("font-size: 20px; font-weight: bold;")
        layout.addWidget(placeholder)
