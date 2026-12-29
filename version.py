from pathlib import Path
import sys

GITHUB_REPO = "NicoGGomez/WindowsOptimizer"

def get_app_version():
    """Lee la versión incluida en el proyecto/ejecutable."""
    if getattr(sys, "frozen", False):
        base = Path(sys._MEIPASS)
    else:
        base = Path(__file__).resolve().parent
    try:
        return (base / "version.txt").read_text(encoding="utf-8").strip()
    except OSError:
        return "1.1.0"

APP_VERSION = get_app_version()
