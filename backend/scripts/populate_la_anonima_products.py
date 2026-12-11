"""
Poblar la BD con productos variados de La Anónima, organizados por categoría.

Uso:
    cd backend && source venv/bin/activate
    python scripts/populate_la_anonima_products.py            # guarda en la base
    python scripts/populate_la_anonima_products.py --dry-run  # solo consola, sin tocar la base

La lógica, y el chequeo de que se haya guardado algo, está en populate_common.py.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from populate_common import main  # noqa: E402
from app.scrapers.la_anonima import LaAnonimaScraper  # noqa: E402

CATEGORIES = {
    "Lácteos":              ["leche entera", "leche descremada", "sachet leche", "yogur", "queso", "margarina"],
    "Bebidas":              ["gaseosa", "agua", "jugo", "cerveza"],
    "Aceites y Condimentos":["aceite girasol", "aceite oliva", "vinagre", "mayonesa"],
    "Limpieza":             ["detergente", "lavandina", "suavizante"],
    "Higiene":              ["shampoo", "jabon", "pasta dental"],
    "Alimentos básicos":    ["arroz", "fideos", "harina 0000", "azucar", "sal"],
    "Desayuno":             ["galletitas", "mermelada", "cafe", "café", "yerba", "yerba mate", "barra proteica"],
}


if __name__ == "__main__":
    sys.exit(main("La Anónima", LaAnonimaScraper, CATEGORIES))
