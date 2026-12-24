import sys
from pathlib import Path


def resource_path(name):
    if getattr(sys, "frozen", False):
        base = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
        return base / name

    here = Path(__file__).resolve().parent
    asset = here / "assets" / name
    return asset if asset.exists() else here / name