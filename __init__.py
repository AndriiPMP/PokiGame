from aqt import gui_hooks, mw
from aqt.qt import QAction
from aqt.utils import showInfo


def get_config() -> dict:
    return mw.addonManager.getConfig(__name__) or {}


def on_open_pokedons() -> None:
    config = get_config()
    status = "включён" if config.get("enabled", True) else "выключен"
    showInfo(f"PokeDons загружен и {status}.")


def on_profile_did_open() -> None:
    config = get_config()
    if not config.get("enabled", True):
        return
    on_open_pokedons()


def init_addon() -> None:
    action = QAction("PokeDons", mw)
    action.triggered.connect(on_open_pokedons)
    mw.form.menuTools.addAction(action)

    gui_hooks.profile_did_open.append(on_profile_did_open)


init_addon()
