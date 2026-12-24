import os
import sys
from pathlib import Path

import PyInstaller.__main__
import PySide6

ROOT = Path(__file__).resolve().parent.parent
WIDGET = ROOT / "widget"
ICON_ICO = WIDGET / "assets" / "icon.ico"
ICON_PNG = WIDGET / "assets" / "icon.png"
NAME = "ClaudeTimerHub"


def qml_source():
    base = Path(PySide6.__file__).resolve().parent
    for candidate in (base / "qml", base / "Qt" / "qml"):
        if candidate.is_dir():
            return candidate
    return None


def main():
    extra_qml = "--extra-qml" in sys.argv
    sep = os.pathsep

    if not ICON_ICO.exists() or not ICON_PNG.exists():
        sys.exit("Icon files are missing. Run: python tools/make_icon.py")

    args = [
        str(WIDGET / "main.py"),
        "--name", NAME,
        "--noconfirm",
        "--clean",
        "--windowed",
        "--icon", str(ICON_ICO),
        "--paths", str(WIDGET),
        "--distpath", str(ROOT / "dist"),
        "--workpath", str(ROOT / "build"),
        "--specpath", str(ROOT / "build"),
        "--add-data", f"{WIDGET / 'Main.qml'}{sep}.",
        "--add-data", f"{WIDGET / 'Alert.qml'}{sep}.",
        "--add-data", f"{ICON_PNG}{sep}.",
        "--hidden-import", "PySide6.QtQuickControls2",
        "--exclude-module", "tkinter",
    ]

    if extra_qml:
        qml = qml_source()
        if qml is None:
            sys.exit("Couldn't find PySide6's qml folder.")
        for module in ("QtQuick", "QtQml"):
            folder = qml / module
            if folder.is_dir():
                args += ["--add-data", f"{folder}{sep}qml/{module}"]

        pyside_dir = Path(PySide6.__file__).resolve().parent
        for pattern in ("Qt6Quick*.dll", "Qt6Qml*.dll"):
            for dll in pyside_dir.glob(pattern):
                if "3D" in dll.name or "Test" in dll.name:
                    continue
                args += ["--add-binary", f"{dll}{sep}."]
        print("Building with the extra QML modules included.")

    PyInstaller.__main__.run(args)

    out = ROOT / "dist" / NAME
    if out.is_dir():
        size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file()) / 1_000_000
        print(f"\nBuilt {out / (NAME + '.exe')}  ({size:.0f} MB in total)")


if __name__ == "__main__":
    main()