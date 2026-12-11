"""
Poblar la BD con productos variados de Chango Más (MasOnline), organizados por categoría.

Uso:
    cd backend && source venv/bin/activate
    python scripts/populate_chango_mas_products.py            # guarda en la base
    python scripts/populate_chango_mas_products.py --dry-run  # solo consola, sin tocar la base

La lógica, y el chequeo de que se haya guardado algo, está en populate_common.py.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from populate_common import COMMON_CATEGORIES, main  # noqa: E402
from app.scrapers.chango_mas import ChangoMasScraper  # noqa: E402

CATEGORIES = COMMON_CATEGORIES


if __name__ == "__main__":
    sys.exit(main("Chango Más (MasOnline)", ChangoMasScraper, CATEGORIES))
