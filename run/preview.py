from __future__ import annotations

import sys
from pathlib import Path

ADDON_ROOT = Path(__file__).resolve().parents[1]
if str(ADDON_ROOT) not in sys.path:
    sys.path.insert(0, str(ADDON_ROOT))

from aqt.qt import QApplication  # noqa: E402

from scripts.windows.main_window import PokeDonsWindow  # noqa: E402


def main() -> None:
    app = QApplication(sys.argv)
    window = PokeDonsWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
