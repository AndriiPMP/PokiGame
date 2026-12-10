from __future__ import annotations

from pathlib import Path

from aqt.qt import (
    QAbstractItemView,
    QAbstractListModel,
    QDialog,
    QIcon,
    QListView,
    QModelIndex,
    QPixmap,
    QSize,
    Qt,
    QVBoxLayout,
    QWidget,
)

ADDON_ROOT = Path(__file__).resolve().parents[3]
ASSETS_DIR = ADDON_ROOT / "assets"
SPRITE_SIZE = 96


def _load_pokemon_sprites() -> list[tuple[str, Path]]:
    if not ASSETS_DIR.exists():
        return []

    sprites = [(path.stem, path) for path in ASSETS_DIR.glob("gen*/*.png")]
    sprites.sort(key=lambda item: (item[1].parent.name, item[0]))
    return sprites


class PokemonGridModel(QAbstractListModel):
    def __init__(
        self,
        sprites: list[tuple[str, Path]],
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._sprites = sprites
        self._icon_cache: dict[int, QIcon] = {}

    def rowCount(self, parent: QModelIndex | None = None) -> int:
        if parent is not None and parent.isValid():
            return 0
        return len(self._sprites)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None

        row = index.row()
        if row < 0 or row >= len(self._sprites):
            return None

        name, path = self._sprites[row]

        if role == Qt.ItemDataRole.DisplayRole:
            return name

        if role == Qt.ItemDataRole.ToolTipRole:
            return f"{name} ({path.parent.name})"

        if role == Qt.ItemDataRole.DecorationRole:
            icon = self._icon_cache.get(row)
            if icon is None:
                pixmap = QPixmap(str(path))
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
        self.setWindowTitle("PokeDons — Список покемонов")
        self.resize(640, 620)

        self._sprites = _load_pokemon_sprites()
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)

        self._list_view = QListView(self)
        self._list_view.setViewMode(QListView.ViewMode.IconMode)
        self._list_view.setResizeMode(QListView.ResizeMode.Adjust)
        self._list_view.setMovement(QListView.Movement.Static)
        self._list_view.setUniformItemSizes(True)
        self._list_view.setWrapping(True)
        self._list_view.setWordWrap(True)
        self._list_view.setIconSize(QSize(SPRITE_SIZE, SPRITE_SIZE))
        self._list_view.setGridSize(QSize(SPRITE_SIZE + 28, SPRITE_SIZE + 36))
        self._list_view.setSpacing(6)
        self._list_view.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)

        self._model = PokemonGridModel(self._sprites, self)
        self._list_view.setModel(self._model)

        layout.addWidget(self._list_view)
