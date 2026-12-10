from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from aqt.qt import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPixmap,
    QProgressBar,
    QPushButton,
    Qt,
    QVBoxLayout,
    QWidget,
)

try:
    from ....database import OwnedPokemon, get_player, set_active_pokemon
    from ...code import xp_progress_ratio, xp_required_for_next_level
except ImportError:
    from database import OwnedPokemon, get_player, set_active_pokemon
    from scripts.code import xp_progress_ratio, xp_required_for_next_level

ADDON_ROOT = Path(__file__).resolve().parents[3]
ASSETS_DIR = ADDON_ROOT / "assets"
SPRITE_SIZE = 192
MAX_FRIENDSHIP_LEVEL = 25


def _make_stat_bar(chunk_color: str, parent: QWidget) -> QProgressBar:
    bar = QProgressBar(parent)
    bar.setRange(0, 100)
    bar.setTextVisible(False)
    bar.setFixedHeight(16)
    bar.setStyleSheet(
        f"""
        QProgressBar {{
            border-left: 2px solid #9ca3af;
            border-right: 2px solid #9ca3af;
            border-top: 1px solid rgba(156, 163, 175, 0.35);
            border-bottom: 1px solid rgba(156, 163, 175, 0.35);
            border-radius: 0px;
            background-color: rgba(128, 128, 128, 0.15);
        }}
        QProgressBar::chunk {{
            background-color: {chunk_color};
        }}
        """
    )
    return bar


class PokemonStatsWindow(QDialog):
    def __init__(
        self,
        pokemon: OwnedPokemon,
        parent: QWidget | None = None,
        on_select_active: Callable[[OwnedPokemon], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self._pokemon = pokemon
        self._on_select_active = on_select_active
        self.setWindowTitle(f"PokeDons — {pokemon.name}")
        self.resize(560, 420)

        self._setup_ui()

    def _setup_ui(self) -> None:
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(16, 16, 16, 16)
        root_layout.setSpacing(14)

        top_row = QHBoxLayout()
        top_row.setSpacing(16)

        # Левая половина — большая картинка покемона
        sprite_frame = QFrame(self)
        sprite_frame.setObjectName("pokemonSpriteFrame")
        sprite_frame.setFixedSize(216, 216)
        sprite_frame.setStyleSheet(
            """
            QFrame#pokemonSpriteFrame {
                border: 1px solid rgba(128, 128, 128, 0.35);
                border-radius: 10px;
            }
            """
        )
        sprite_layout = QVBoxLayout(sprite_frame)
        sprite_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        sprite_label = QLabel(sprite_frame)
        sprite_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sprite_path = ASSETS_DIR / self._pokemon.asset_path
        if sprite_path.exists():
            pixmap = QPixmap(str(sprite_path)).scaled(
                SPRITE_SIZE,
                SPRITE_SIZE,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.FastTransformation,
            )
            sprite_label.setPixmap(pixmap)
        sprite_layout.addWidget(sprite_label)
        top_row.addWidget(sprite_frame)

        # Правая половина — имя, кнопка переименования, LVL. + XP, FP. + дружба
        info_col = QVBoxLayout()
        info_col.setSpacing(14)
        info_col.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        name_row = QHBoxLayout()
        name_row.setSpacing(8)
        self._name_label = QLabel(self._pokemon.name, self)
        self._name_label.setStyleSheet("font-size: 20px; font-weight: bold;")
        name_row.addWidget(self._name_label)

        rename_btn = QPushButton("Изменить", self)
        rename_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        rename_btn.clicked.connect(self._on_rename_clicked)
        name_row.addWidget(rename_btn)

        is_active = get_player().active_pokemon == self._pokemon.name
        self._select_btn = QPushButton("Выбран" if is_active else "Выбрать", self)
        self._select_btn.setEnabled(not is_active)
        self._select_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._select_btn.clicked.connect(self._on_select_clicked)
        name_row.addWidget(self._select_btn)

        name_row.addStretch()
        info_col.addLayout(name_row)

        # Полоска здоровья (красная)
        hp_row = QHBoxLayout()
        hp_row.setSpacing(8)
        self._hp_label = QLabel(f"HP. {self._pokemon.hp}/{self._pokemon.max_hp}", self)
        self._hp_label.setFixedWidth(92)
        self._hp_label.setStyleSheet("font-size: 13px; font-weight: bold;")
        hp_row.addWidget(self._hp_label)

        self._hp_bar = _make_stat_bar("#ef4444", self)
        hp_percent = round((self._pokemon.hp / max(1, self._pokemon.max_hp)) * 100)
        self._hp_bar.setValue(min(100, max(0, hp_percent)))
        self._hp_bar.setToolTip(f"{self._pokemon.hp} / {self._pokemon.max_hp} HP")
        hp_row.addWidget(self._hp_bar, stretch=1)
        info_col.addLayout(hp_row)

        # Полоска уровня и опыта (голубая)
        xp_row = QHBoxLayout()
        xp_row.setSpacing(8)
        self._lvl_label = QLabel(f"LVL. {self._pokemon.level}", self)
        self._lvl_label.setFixedWidth(92)
        self._lvl_label.setStyleSheet("font-size: 13px; font-weight: bold;")
        xp_row.addWidget(self._lvl_label)

        self._xp_bar = _make_stat_bar("#38bdf8", self)
        xp_ratio = xp_progress_ratio(self._pokemon.level, self._pokemon.xp)
        self._xp_bar.setValue(round(xp_ratio * 100))
        needed_xp = xp_required_for_next_level(self._pokemon.level)
        if needed_xp > 0:
            self._xp_bar.setToolTip(f"{self._pokemon.xp} / {needed_xp} XP")
        else:
            self._xp_bar.setToolTip("MAX LEVEL")
        xp_row.addWidget(self._xp_bar, stretch=1)
        info_col.addLayout(xp_row)

        # Полоска дружбы (зелёная)
        fp_row = QHBoxLayout()
        fp_row.setSpacing(8)
        self._fp_label = QLabel(f"FP. {self._pokemon.friendship_level}", self)
        self._fp_label.setFixedWidth(92)
        self._fp_label.setStyleSheet("font-size: 13px; font-weight: bold;")
        fp_row.addWidget(self._fp_label)

        self._fp_bar = _make_stat_bar("#22c55e", self)
        fp_percent = round((self._pokemon.friendship_level / MAX_FRIENDSHIP_LEVEL) * 100)
        self._fp_bar.setValue(min(100, max(0, fp_percent)))
        self._fp_bar.setToolTip(
            f"Уровень дружбы: {self._pokemon.friendship_level} / "
            f"{MAX_FRIENDSHIP_LEVEL} (опыт: {self._pokemon.friendship_xp})"
        )
        fp_row.addWidget(self._fp_bar, stretch=1)
        info_col.addLayout(fp_row)

        top_row.addLayout(info_col, stretch=1)
        root_layout.addLayout(top_row)

        # Нижняя часть на всю ширину — описание / мини-история покемона
        desc_frame = QFrame(self)
        desc_frame.setObjectName("pokemonDescFrame")
        desc_frame.setStyleSheet(
            """
            QFrame#pokemonDescFrame {
                border: 1px solid rgba(128, 128, 128, 0.35);
                border-radius: 8px;
            }
            """
        )
        desc_layout = QVBoxLayout(desc_frame)
        desc_layout.setContentsMargins(12, 10, 12, 10)
        desc_layout.setSpacing(4)

        desc_title = QLabel("Описание", desc_frame)
        desc_title.setStyleSheet("font-size: 13px; font-weight: bold;")
        desc_layout.addWidget(desc_title)

        self._desc_label = QLabel(
            self._pokemon.description or "Описание отсутствует.",
            desc_frame,
        )
        self._desc_label.setWordWrap(True)
        self._desc_label.setStyleSheet("font-size: 13px;")
        desc_layout.addWidget(self._desc_label)
        desc_layout.addStretch()

        root_layout.addWidget(desc_frame, stretch=1)

    def _on_rename_clicked(self) -> None:
        pass

    def _on_select_clicked(self) -> None:
        set_active_pokemon(self._pokemon.name)
        self._select_btn.setText("Выбран")
        self._select_btn.setEnabled(False)
        if self._on_select_active is not None:
            self._on_select_active(self._pokemon)
