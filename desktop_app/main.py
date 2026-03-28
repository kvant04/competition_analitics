"""
Точка входа: нативное PyQt6-приложение (без браузера и без uvicorn).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path


def _prepare_runtime() -> None:
    frozen = getattr(sys, "frozen", False)
    if frozen:
        bundle = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
        data = Path(sys.executable).resolve().parent
        os.environ.setdefault("COMPETITOR_MONITOR_BUNDLE_ROOT", str(bundle))
        os.environ.setdefault("COMPETITOR_MONITOR_DATA_DIR", str(data))
        os.chdir(data)
    else:
        root = Path(__file__).resolve().parent.parent
        os.chdir(root)

    desktop = Path(__file__).resolve().parent
    root = Path(__file__).resolve().parent.parent
    if frozen:
        root = Path(getattr(sys, "_MEIPASS"))
    for p in (root, desktop):
        s = str(p)
        if s not in sys.path:
            sys.path.insert(0, s)


def main() -> int:
    _prepare_runtime()
    from main_window import run_app

    return run_app()


if __name__ == "__main__":
    raise SystemExit(main())
