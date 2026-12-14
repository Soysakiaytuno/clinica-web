import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DJANGO_DIR = str(ROOT / "django")
FLASK_DIR = str(ROOT / "flask")

for ruta in (DJANGO_DIR, FLASK_DIR):
    if ruta not in sys.path:
        sys.path.insert(0, ruta)
