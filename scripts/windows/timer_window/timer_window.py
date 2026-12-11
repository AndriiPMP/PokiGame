from __future__ import annotations

from collections.abc import Callable

from aqt.qt import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    Qt,
    QTimer,
    QVBoxLayout,
    QWidget,
)

try:
    from ...code import claim_timer_rewards
except ImportError:
    from scripts.code import claim_timer_rewards


class TimerWindow(QDialog):
    def __init__(
        self,
        parent: QWidget | None = None,
        on_coins_updated: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("PokeDons — Таймер")
        self.setFixedSize(380, 240)

        self._on_coins_updated = on_coins_updated
        self._elapsed_seconds = 0
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._on_tick)

        self._setup_ui()
        self._update_display()
        self._update_buttons()

    def _setup_ui(self) -> None:
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(20, 24, 20, 20)
        root_layout.setSpacing(20)

        root_layout.addStretch()

        self._time_label = QLabel("00:00:00", self)
        self._time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._time_label.setStyleSheet(
            "font-size: 48px; font-weight: bold; font-family: 'Consolas', monospace;"
        )
        root_layout.addWidget(self._time_label)

        root_layout.addStretch()

        buttons_row = QHBoxLayout()
        buttons_row.setSpacing(12)
        buttons_row.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._pause_btn = QPushButton("⏸ Пауза", self)
        self._pause_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._pause_btn.setMinimumSize(96, 40)
        self._pause_btn.setStyleSheet("font-size: 14px; font-weight: bold;")
        self._pause_btn.clicked.connect(self.pause_timer)
        buttons_row.addWidget(self._pause_btn)

        self._play_btn = QPushButton("▶ Старт", self)
        self._play_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._play_btn.setMinimumSize(96, 40)
        self._play_btn.setStyleSheet("font-size: 14px; font-weight: bold;")
        self._play_btn.clicked.connect(self.start_timer)
        buttons_row.addWidget(self._play_btn)

        self._stop_btn = QPushButton("⏹ Сброс", self)
        self._stop_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._stop_btn.setMinimumSize(96, 40)
        self._stop_btn.setStyleSheet("font-size: 14px; font-weight: bold;")
        self._stop_btn.clicked.connect(self.reset_timer)
        buttons_row.addWidget(self._stop_btn)

        root_layout.addLayout(buttons_row)

    def _on_tick(self) -> None:
        self._elapsed_seconds += 1
        self._update_display()

    def _update_display(self) -> None:
        hours = self._elapsed_seconds // 3600
        minutes = (self._elapsed_seconds % 3600) // 60
        seconds = self._elapsed_seconds % 60
        self._time_label.setText(f"{hours:02d}:{minutes:02d}:{seconds:02d}")

    def _update_buttons(self) -> None:
        running = self._timer.isActive()
        self._play_btn.setEnabled(not running)
        self._pause_btn.setEnabled(running)
        self._stop_btn.setEnabled(running or self._elapsed_seconds > 0)

    def start_timer(self) -> None:
        if not self._timer.isActive():
            self._timer.start()
        self._update_buttons()

    def pause_timer(self) -> None:
        if self._timer.isActive():
            self._timer.stop()
        self._update_buttons()

    def reset_timer(self) -> None:
        self._timer.stop()
        elapsed = self._elapsed_seconds
        self._elapsed_seconds = 0
        self._update_display()
        self._update_buttons()

        if elapsed > 0:
            result = claim_timer_rewards(elapsed)
            if result.coins_earned > 0:
                if self._on_coins_updated is not None:
                    self._on_coins_updated()
                QMessageBox.information(
                    self,
                    "PokeDons — Таймер",
                    f"Начислено монет: +{result.coins_earned} (всего: {result.new_total_coins}).",
                    QMessageBox.StandardButton.Ok,
                )
