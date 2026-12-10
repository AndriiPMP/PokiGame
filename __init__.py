from aqt import mw
from aqt.qt import QAction
from aqt.utils import showInfo


def get_config() -> dict:
    return mw.addonManager.getConfig(__name__) or {}


def on_open_pokedons() -> None:
    config = get_config()
    status = "включён" if config.get("enabled", True) else "выключен"
    showInfo(f"PokeDons загружен и {status}.")


def init_addon() -> None:
    action = QAction("PokeDons", mw)
    action.triggered.connect(on_open_pokedons)
    mw.form.menuTools.addAction(action)


init_addon()
