from __future__ import annotations

from aqt.qt import QDialog, QVBoxLayout, QWidget


class ChooseWindow(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("PokeDons — Выбор")
        self.resize(520, 420)
        self._setup_ui()

    def _setup_ui(self) -> None:
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(16, 16, 16, 16)
        root_layout.setSpacing(12)
