import json
import os
import shutil
import sys
from pathlib import Path

APP_NAME = "ClaudeTimerHub"


def _data_dir():
    base = os.environ.get("APPDATA")
    root = Path(base) if base else Path.home() / "AppData" / "Roaming"
    folder = root / APP_NAME
    folder.mkdir(parents=True, exist_ok=True)
    return folder


DATA_DIR = _data_dir()
CONFIG_FILE = DATA_DIR / "config.json"
STATE_FILE = DATA_DIR / "state.json"
UI_FILE = DATA_DIR / "ui.json"


def _legacy_dir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


def migrate_legacy():
    for name in ("config.json", "state.json"):
        target = DATA_DIR / name
        source = _legacy_dir() / name
        if not target.exists() and source.exists():
            shutil.copy2(source, target)


def read_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def write_json(path, data):
    temp = path.with_suffix(".tmp")
    with open(temp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(temp, path)


def find_chrome(config):
    configured = config.get("chrome_path")
    if configured and Path(configured).exists():
        return configured

    candidates = [
        Path(os.environ.get("PROGRAMFILES", "C:/Program Files")) / "Google/Chrome/Application/chrome.exe",
        Path(os.environ.get("PROGRAMFILES(X86)", "C:/Program Files (x86)")) / "Google/Chrome/Application/chrome.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Google/Chrome/Application/chrome.exe",
    ]
    for path in candidates:
        if path.exists():
            return str(path)
    return None