from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from aqt.qt import (
    QColor,
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QIcon,
    QLabel,
    QPainter,
    QPen,
    QPixmap,
    QProgressBar,
    QPushButton,
    Qt,
    QVBoxLayout,
    QWidget,
)

try:
    from ....database import (
        OwnedPokemon,
        OwnedPokemonAbility,
        get_owned_pokemon_abilities,
        get_player,
        get_pokemon_by_id,
        get_pokemon_by_name,
        set_active_pokemon,
    )
    from ...code import (
        SKILL_MAX_LEVEL,
        calculate_max_pokemon_power,
        calculate_pokemon_power,
        max_skill_level_for_pokemon,
        skill_total_xp,
        xp_progress_ratio,
        xp_required_for_next_level,
    )
except ImportError:
    from database import (
        OwnedPokemon,
        OwnedPokemonAbility,
        get_owned_pokemon_abilities,
        get_player,
        get_pokemon_by_id,
        get_pokemon_by_name,
        set_active_pokemon,
    )
    from scripts.code import (
        SKILL_MAX_LEVEL,
        calculate_max_pokemon_power,
        calculate_pokemon_power,
        max_skill_level_for_pokemon,
        skill_total_xp,
        xp_progress_ratio,
        xp_required_for_next_level,
    )

ADDON_ROOT = Path(__file__).resolve().parents[3]
ASSETS_DIR = ADDON_ROOT / "assets"
SPRITE_SIZE = 192
MAX_FRIENDSHIP_LEVEL = 25
MAX_EQUIPPED_SKILLS = 4

ELEMENT_COLORS: dict[str, tuple[str, str]] = {
    "Normal": ("#AAAA99", "#888877"),
    "Fire": ("#FF4422", "#CC3311"),
    "Water": ("#3399FF", "#2277CC"),
    "Electric": ("#FFCC33", "#CC9911"),
    "Grass": ("#77CC55", "#55AA33"),
    "Ice": ("#66CCFF", "#44AADD"),
    "Fighting": ("#BB5544", "#993322"),
    "Poison": ("#AA5599", "#883377"),
    "Ground": ("#DDBB55", "#BB9933"),
    "Flying": ("#8899FF", "#6677DD"),
    "Psychic": ("#FF5599", "#DD3377"),
    "Bug": ("#AABB22", "#889911"),
    "Rock": ("#BBAA66", "#998844"),
    "Ghost": ("#6666BB", "#444499"),
    "Dragon": ("#7766EE", "#5544CC"),
    "Dark": ("#775544", "#553322"),
    "Steel": ("#AAAABB", "#888899"),
    "Fairy": ("#EE99EE", "#CC77CC"),
}


def _get_evolution_stage_bounds(pokemon_id: int) -> tuple[int, int]:
    """Look up `(stage, max_stage)` in `pokemon` table by `owned_pokemon.pokemon_id`."""
    poke = get_pokemon_by_id(pokemon_id)
    if poke is None:
        return 1, 1
    return poke.stage, max(poke.stage, poke.max_stage)


def _make_type_badge(element_name: str, parent: QWidget) -> QLabel:
    bg, border = ELEMENT_COLORS.get(element_name, ("#888888", "#666666"))
    badge = QLabel(element_name.upper(), parent)
    badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
    badge.setMinimumWidth(68)
    badge.setStyleSheet(
        f"""
        QLabel {{
            background-color: {bg};
            border: 1px solid {border};
            border-radius: 5px;
            color: #ffffff;
            font-size: 11px;
            font-weight: bold;
            padding: 3px 10px;
        }}
        """
    )
    return badge


def _make_buff_badge(buff_name: str, parent: QWidget) -> QLabel:
    badge = QLabel(buff_name.upper(), parent)
    badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
    badge.setMinimumWidth(68)
    badge.setStyleSheet(
        """
        QLabel {
            background-color: transparent;
            border: 1px solid rgba(255, 255, 255, 0.55);
            border-radius: 5px;
            font-size: 11px;
            font-weight: bold;
            padding: 3px 10px;
        }
        """
    )
    return badge


def _make_green_check_icon() -> QIcon:
    pixmap = QPixmap(16, 16)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor("#22c55e"), 2.4)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.drawLine(3, 8, 6, 12)
    painter.drawLine(6, 12, 13, 4)
    painter.end()
    return QIcon(pixmap)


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
        self.resize(580, 560)

        self._ability_stats: dict[str, OwnedPokemonAbility] = {}
        self._selected_skills: list[str | None] = [None] * MAX_EQUIPPED_SKILLS
        self._skill_rows: list[tuple[QLabel, QLabel, QProgressBar]] = []
        self._check_icon = _make_green_check_icon()
        self._max_atk = 1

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

        current_stage, max_stage = _get_evolution_stage_bounds(self._pokemon.pokemon_id)
        evl_label = QLabel(f"EVL. {current_stage}/{max_stage}", sprite_frame)
        evl_label.setStyleSheet(
            """
            QLabel {
                font-size: 11px;
                font-weight: bold;
                padding: 2px 6px;
                border: 1px solid rgba(156, 163, 175, 0.5);
                border-radius: 4px;
                background-color: rgba(15, 23, 42, 0.65);
                color: #f8fafc;
            }
            """
        )
        evl_label.adjustSize()
        evl_label.move(8, 8)
        evl_label.raise_()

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

        # Тип (стихия) покемона из каталога
        catalog_pokemon = get_pokemon_by_name(self._pokemon.name)
        raw_elements = catalog_pokemon.element if catalog_pokemon is not None else ""
        elements = [part.strip() for part in raw_elements.split(",") if part.strip()]

        type_row = QHBoxLayout()
        type_row.setSpacing(6)
        type_label = QLabel("Тип:", self)
        type_label.setStyleSheet("font-size: 13px; font-weight: bold;")
        type_row.addWidget(type_label)

        for element in elements:
            type_row.addWidget(_make_type_badge(element, self))

        type_row.addStretch()
        info_col.addLayout(type_row)

        # Бафы покемона из owned_pokemon.buffs
        buffs = [part.strip() for part in self._pokemon.buffs.split(",") if part.strip()]
        if buffs:
            buffs_row = QHBoxLayout()
            buffs_row.setSpacing(6)
            buffs_label = QLabel("Бафы:", self)
            buffs_label.setStyleSheet("font-size: 13px; font-weight: bold;")
            buffs_row.addWidget(buffs_label)

            for buff in buffs:
                buffs_row.addWidget(_make_buff_badge(buff, self))

            buffs_row.addStretch()
            info_col.addLayout(buffs_row)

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

        # Полоска атаки (оранжевая)
        rarity = catalog_pokemon.rarity if catalog_pokemon is not None else "Common"
        self._pokemon_stage = catalog_pokemon.stage if catalog_pokemon is not None else 1
        total_abilities_for_max = (
            len([a.strip() for a in catalog_pokemon.ability.split(",") if a.strip()])
            if catalog_pokemon is not None
            else 1
        )
        self._max_atk = calculate_max_pokemon_power(
            rarity,
            total_abilities_for_max,
            stage=self._pokemon_stage,
        )

        atk_row = QHBoxLayout()
        atk_row.setSpacing(8)
        self._atk_label = QLabel(f"ATK. 0/{self._max_atk}", self)
        self._atk_label.setFixedWidth(92)
        self._atk_label.setStyleSheet("font-size: 13px; font-weight: bold;")
        atk_row.addWidget(self._atk_label)

        self._atk_bar = _make_stat_bar("#f97316", self)
        self._atk_bar.setValue(0)
        atk_row.addWidget(self._atk_bar, stretch=1)
        info_col.addLayout(atk_row)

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

        # Блок скилов на всю ширину окна
        skills_col = QVBoxLayout()
        skills_col.setSpacing(8)

        total_abilities = (
            [a.strip() for a in catalog_pokemon.ability.split(",") if a.strip()]
            if catalog_pokemon is not None
            else []
        )
        owned_abilities = [a.strip() for a in self._pokemon.ability.split(",") if a.strip()]
        self._ability_stats = {
            ab.ability_name: ab for ab in get_owned_pokemon_abilities(self._pokemon.id)
        }
        for idx, ab_name in enumerate(owned_abilities[:MAX_EQUIPPED_SKILLS]):
            self._selected_skills[idx] = ab_name

        skills_header = QHBoxLayout()
        skills_header.setSpacing(10)

        self._skill_combo = QComboBox(self)
        self._skill_combo.addItem("Выбрать скил")
        for ab_name in owned_abilities:
            self._skill_combo.addItem(ab_name)
        self._skill_combo.activated.connect(self._on_skill_selected)
        skills_header.addWidget(self._skill_combo, stretch=1)

        opened_count = len(owned_abilities)
        total_count = max(opened_count, len(total_abilities))
        self._skills_count_label = QLabel(f"{opened_count} / {total_count}", self)
        self._skills_count_label.setStyleSheet("font-size: 13px; font-weight: bold;")
        self._skills_count_label.setToolTip(f"Открыто скилов: {opened_count} из {total_count}")
        skills_header.addWidget(self._skills_count_label)
        skills_col.addLayout(skills_header)

        for _ in range(MAX_EQUIPPED_SKILLS):
            skill_row = QHBoxLayout()
            skill_row.setSpacing(10)

            name_lbl = QLabel("• не выбран", self)
            name_lbl.setMinimumWidth(140)
            name_lbl.setStyleSheet("font-size: 13px;")
            skill_row.addWidget(name_lbl)

            lvl_lbl = QLabel("—", self)
            lvl_lbl.setFixedWidth(52)
            lvl_lbl.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            lvl_lbl.setStyleSheet("font-size: 12px; font-weight: bold;")
            skill_row.addWidget(lvl_lbl)

            bar = _make_stat_bar("#38bdf8", self)
            bar.setValue(0)
            skill_row.addWidget(bar, stretch=1)

            self._skill_rows.append((name_lbl, lvl_lbl, bar))
            skills_col.addLayout(skill_row)

        self._refresh_skill_rows()
        root_layout.addLayout(skills_col)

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

    def _refresh_skill_rows(self) -> None:
        selected_set = {s for s in self._selected_skills if s is not None}
        for i in range(1, self._skill_combo.count()):
            ab_name = self._skill_combo.itemText(i)
            self._skill_combo.setItemIcon(
                i,
                self._check_icon if ab_name in selected_set else QIcon(),
            )

        max_skill_lvl = max_skill_level_for_pokemon(self._pokemon.level)
        for idx, (name_lbl, lvl_lbl, bar) in enumerate(self._skill_rows):
            ab_name = self._selected_skills[idx]
            if ab_name is not None:
                ab_data = self._ability_stats.get(ab_name)
                level = ab_data.level if ab_data is not None else 1
                xp = ab_data.xp if ab_data is not None else 0
                name_lbl.setText(f"• {ab_name}")
                lvl_lbl.setText(f"{level} / {max_skill_lvl}")
                bar.setValue(min(100, max(0, round((level / max(1, max_skill_lvl)) * 100))))
                bar.setToolTip(
                    f"{ab_name}: уровень {level} из {max_skill_lvl} "
                    f"(макс. {SKILL_MAX_LEVEL}, XP: {xp})"
                )
            else:
                name_lbl.setText("• не выбран")
                lvl_lbl.setText("—")
                bar.setValue(0)
                bar.setToolTip("")

        selected_xps = [
            skill_total_xp(self._ability_stats[ab].level, self._ability_stats[ab].xp)
            if ab in self._ability_stats
            else 0
            for ab in self._selected_skills
            if ab is not None
        ]
        current_atk = calculate_pokemon_power(
            self._pokemon.max_hp,
            selected_xps,
            stage=self._pokemon_stage,
            buffs=self._pokemon.buffs,
        )
        self._atk_label.setText(f"ATK. {current_atk}/{self._max_atk}")
        atk_percent = round((current_atk / max(1, self._max_atk)) * 100)
        self._atk_bar.setValue(min(100, max(0, atk_percent)))
        self._atk_bar.setToolTip(f"Атака: {current_atk} / {self._max_atk}")

    def _on_skill_selected(self, index: int) -> None:
        if index <= 0:
            return
        ab_name = self._skill_combo.itemText(index)
        if ab_name in self._selected_skills:
            selected_count = sum(1 for s in self._selected_skills if s is not None)
            if selected_count > 1:
                slot = self._selected_skills.index(ab_name)
                self._selected_skills[slot] = None
        elif None in self._selected_skills:
            slot = self._selected_skills.index(None)
            self._selected_skills[slot] = ab_name
        self._refresh_skill_rows()
        self._skill_combo.blockSignals(True)
        self._skill_combo.setCurrentIndex(0)
        self._skill_combo.blockSignals(False)

    def _on_rename_clicked(self) -> None:
        pass

    def _on_select_clicked(self) -> None:
        set_active_pokemon(self._pokemon.name)
        self._select_btn.setText("Выбран")
        self._select_btn.setEnabled(False)
        if self._on_select_active is not None:
            self._on_select_active(self._pokemon)
