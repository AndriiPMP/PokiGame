from __future__ import annotations

import atexit
import gc
import os
import shutil
import sys
import tempfile
import unittest
import warnings
from pathlib import Path
from unittest.mock import patch

# Silence ResourceWarning from sqlite3 connections kept open until GC in db.py
warnings.filterwarnings("ignore", category=ResourceWarning, message="unclosed database")

# Ensure offscreen Qt rendering before importing PyQt6 / aqt.qt
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ADDON_ROOT = Path(__file__).resolve().parents[1]
if str(ADDON_ROOT) not in sys.path:
    sys.path.insert(0, str(ADDON_ROOT))

import database.db as db_module  # noqa: E402

_TEMPLATE_DIR: tempfile.TemporaryDirectory[str] | None = None
_TEMPLATE_DB_PATH: Path | None = None
_QAPP = None


def _cleanup_template_dir() -> None:
    global _TEMPLATE_DIR, _TEMPLATE_DB_PATH
    gc.collect()
    if _TEMPLATE_DIR is not None:
        _TEMPLATE_DIR.cleanup()
        _TEMPLATE_DIR = None
        _TEMPLATE_DB_PATH = None


atexit.register(_cleanup_template_dir)


def get_seeded_template_db() -> Path:
    """Create a fully seeded SQLite template once per test process for fast isolation."""
    global _TEMPLATE_DIR, _TEMPLATE_DB_PATH
    if _TEMPLATE_DB_PATH is not None and _TEMPLATE_DB_PATH.exists():
        return _TEMPLATE_DB_PATH

    _TEMPLATE_DIR = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
    tmp_dir = Path(_TEMPLATE_DIR.name)
    template_path = tmp_dir / "template_pokedons.db"

    with (
        patch.object(db_module, "USER_FILES_DIR", tmp_dir),
        patch.object(db_module, "DB_PATH", template_path),
    ):
        db_module.init_db()
    gc.collect()

    _TEMPLATE_DB_PATH = template_path
    return template_path


def get_qapp():
    """Return a shared offscreen QApplication instance for widget tests."""
    global _QAPP
    from aqt.qt import QApplication

    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    _QAPP = app
    return app


class IsolatedDbTestCase(unittest.TestCase):
    """Base test case that isolates every test into its own temporary SQLite DB.

    Never touches the real ``user_files/pokedons.db``.
    Set ``seed_from_template = False`` on a subclass to start from an empty directory
    without a pre-created database file.
    """

    seed_from_template: bool = True

    def setUp(self) -> None:
        super().setUp()
        warnings.filterwarnings("ignore", category=ResourceWarning, message="unclosed database")
        self._tmp_dir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.tmp_path = Path(self._tmp_dir.name)
        self.db_path = self.tmp_path / "pokedons.db"

        if self.seed_from_template:
            shutil.copy2(get_seeded_template_db(), self.db_path)

        self._patch_user_dir = patch.object(db_module, "USER_FILES_DIR", self.tmp_path)
        self._patch_db_path = patch.object(db_module, "DB_PATH", self.db_path)
        self._patch_user_dir.start()
        self._patch_db_path.start()

    def tearDown(self) -> None:
        self._patch_db_path.stop()
        self._patch_user_dir.stop()
        gc.collect()
        self._tmp_dir.cleanup()
        super().tearDown()
