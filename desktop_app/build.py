"""
Сборка Windows .exe (PyInstaller + PyQt6), без WebEngine и без uvicorn.

Из корня репозитория:
  pip install -r requirements.txt -r desktop_app/requirements-desktop.txt
  python desktop_app/build.py

Результат: desktop_app/dist/CompetitorMonitor/CompetitorMonitor.exe
Рядом с exe: .env (скопируйте из env.example.txt).
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

DESKTOP = Path(__file__).resolve().parent
ROOT = DESKTOP.parent
DIST_NAME = "CompetitorMonitor"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--console",
        action="store_true",
        help="Консоль для отладки",
    )
    parser.add_argument(
        "--onefile",
        action="store_true",
        help="Один файл .exe (медленный старт; при проблемах с Qt используйте режим по умолчанию)",
    )
    args = parser.parse_args()

    if not (ROOT / "backend").is_dir():
        print("Нужна папка backend/ рядом с desktop_app (корень репозитория).")
        return 1

    sep = ";" if sys.platform == "win32" else ":"
    backend = ROOT / "backend"

    pyi_args = [
        sys.executable,
        "-m",
        "PyInstaller",
        str(DESKTOP / "main.py"),
        f"--name={DIST_NAME}",
        "--onefile" if args.onefile else "--onedir",
        "--noconfirm",
        "--clean",
        "--windowed" if not args.console else "--console",
        f"--paths={ROOT}",
        f"--add-data={backend}{sep}backend",
        f"--distpath={DESKTOP / 'dist'}",
        f"--workpath={DESKTOP / 'build'}",
        f"--specpath={DESKTOP}",
        "--hidden-import=main_window",
        "--hidden-import=desktop_logic",
        "--hidden-import=formatters",
        "--hidden-import=backend.config",
        "--hidden-import=backend.models.schemas",
        "--hidden-import=backend.services.openai_service",
        "--hidden-import=backend.services.parser_service",
        "--hidden-import=backend.services.history_service",
        "--collect-all=openai",
        "--collect-all=httpx",
        "--collect-all=httpcore",
        "--collect-all=anyio",
        "--collect-all=h11",
        "--collect-all=certifi",
        "--collect-all=dotenv",
        "--collect-all=python_multipart",
        "--collect-all=bs4",
        "--collect-all=beautifulsoup4",
        "--collect-all=lxml",
        "--collect-all=selenium",
        "--collect-all=webdriver_manager",
        "--collect-all=pydantic",
        "--collect-all=pydantic_settings",
        "--collect-all=PyQt6",
    ]

    print("PyInstaller:", " ".join(pyi_args[2:]))
    subprocess.check_call(pyi_args, cwd=str(DESKTOP))

    dist_dir = DESKTOP / "dist" / DIST_NAME
    exe_only = DESKTOP / "dist" / f"{DIST_NAME}.exe"
    target_dir = dist_dir if dist_dir.is_dir() else exe_only.parent
    example = ROOT / "env.example.txt"
    if example.is_file():
        if dist_dir.is_dir():
            shutil.copy2(example, dist_dir / "env.example.txt")
            print(f"Скопирован env.example.txt -> {dist_dir}")
        elif exe_only.is_file():
            shutil.copy2(example, exe_only.parent / "env.example.txt")

    out = dist_dir if dist_dir.is_dir() else exe_only
    print("\nГотово:", out)
    print("Положите .env рядом с CompetitorMonitor.exe и запустите.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
