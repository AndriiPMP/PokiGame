from __future__ import annotations

from aqt import gui_hooks, mw
from aqt.qt import QAction

from .scripts.code import register_review_rewards
from .scripts.windows.main_window import PokeDonsWindow

_window: PokeDonsWindow | None = None


def get_config() -> dict:
    return mw.addonManager.getConfig(__name__) or {}


def show_pokedons_window() -> None:
    global _window
    if _window is None:
        _window = PokeDonsWindow()
    _window.show()
    _window.raise_()
    _window.activateWindow()


def on_profile_did_open() -> None:
    config = get_config()
    if not config.get("enabled", True):
        return
    show_pokedons_window()


def _on_coins_updated(_new_total: int) -> None:
    if _window is not None:
        _window.refresh_coins()


def init_addon() -> None:
    action = QAction("PokeDons", mw)
    action.triggered.connect(show_pokedons_window)
    mw.form.menuTools.addAction(action)

    gui_hooks.profile_did_open.append(on_profile_did_open)
    register_review_rewards(on_coins_updated=_on_coins_updated)


init_addon()
