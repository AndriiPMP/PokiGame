from __future__ import annotations

from pathlib import Path

from aqt.qt import (
    QAbstractItemView,
    QAbstractListModel,
    QDialog,
    QIcon,
    QLabel,
    QListView,
    QModelIndex,
    QPixmap,
    QSize,
    Qt,
    QVBoxLayout,
    QWidget,
)

try:
    from ....database import (
        OwnedPokemon,
        get_all_pokemon,
        get_owned_pokemon,
        init_db,
    )
except ImportError:
    from database import (
        OwnedPokemon,
        get_all_pokemon,
        get_owned_pokemon,
        init_db,
    )

ADDON_ROOT = Path(__file__).resolve().parents[3]
ASSETS_DIR = ADDON_ROOT / "assets"
SPRITE_SIZE = 96


class OwnedPokemonGridModel(QAbstractListModel):
    def __init__(
        self,
        pokemon_list: list[OwnedPokemon],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._pokemon_list = pokemon_list
        self._icon_cache: dict[int, QIcon] = {}

    def set_pokemon(self, pokemon_list: list[OwnedPokemon]) -> None:
        self.beginResetModel()
        self._pokemon_list = pokemon_list
        self._icon_cache.clear()
        self.endResetModel()

    def rowCount(self, parent: QModelIndex | None = None) -> int:
        if parent is not None and parent.isValid():
            return 0
        return len(self._pokemon_list)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None

        row = index.row()
        if row < 0 or row >= len(self._pokemon_list):
            return None

        pokemon = self._pokemon_list[row]

        if role == Qt.ItemDataRole.DisplayRole:
            return f"{pokemon.name}\nLv. {pokemon.level}"

        if role == Qt.ItemDataRole.ToolTipRole:
            return (
                f"{pokemon.name} ({pokemon.generation})\n"
                f"Уровень: {pokemon.level} | Опыт: {pokemon.xp}"
            )

        if role == Qt.ItemDataRole.DecorationRole:
            icon = self._icon_cache.get(row)
            if icon is None:
                sprite_path = ASSETS_DIR / pokemon.asset_path
                pixmap = QPixmap(str(sprite_path))
                if not pixmap.isNull():
                    pixmap = pixmap.scaled(
                        SPRITE_SIZE,
                        SPRITE_SIZE,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.FastTransformation,
                    )
                icon = QIcon(pixmap)
                self._icon_cache[row] = icon
            return icon

        return None


class PokemonListWindow(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("PokeDons — Мои покемоны")
        self.resize(640, 620)

        init_db()
        self._setup_ui()
        self.refresh()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        self._counter_label = QLabel(self)
        self._counter_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._counter_label.setStyleSheet(
            """
            font-size: 14px;
            font-weight: bold;
            padding: 6px 12px;
            border: 1px solid rgba(128, 128, 128, 0.35);
            border-radius: 6px;
            """
        )
        layout.addWidget(self._counter_label)

        self._empty_label = QLabel("У вас пока нет покемонов", self)
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._empty_label.setStyleSheet("font-size: 18px; color: gray;")
        layout.addWidget(self._empty_label)

        self._list_view = QListView(self)
        self._list_view.setViewMode(QListView.ViewMode.IconMode)
        self._list_view.setResizeMode(QListView.ResizeMode.Adjust)
        self._list_view.setMovement(QListView.Movement.Static)
        self._list_view.setUniformItemSizes(True)
        self._list_view.setWrapping(True)
        self._list_view.setWordWrap(True)
        self._list_view.setIconSize(QSize(SPRITE_SIZE, SPRITE_SIZE))
        self._list_view.setGridSize(QSize(SPRITE_SIZE + 28, SPRITE_SIZE + 44))
        self._list_view.setSpacing(6)
        self._list_view.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)

        self._model = OwnedPokemonGridModel([], self)
        self._list_view.setModel(self._model)
        layout.addWidget(self._list_view)

    def refresh(self) -> None:
        owned = get_owned_pokemon()
        total = len(get_all_pokemon())
        self._counter_label.setText(f"В коллекции: {len(owned)} / {total}")
        self._model.set_pokemon(owned)
        has_any = bool(owned)
        self._list_view.setVisible(has_any)
        self._empty_label.setVisible(not has_any)
