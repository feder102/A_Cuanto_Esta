"""
Poblar la BD con productos variados de Carrefour, organizados por categoría.

Uso:
    cd backend && source venv/bin/activate
    python scripts/populate_carrefour_products.py            # guarda en la base
    python scripts/populate_carrefour_products.py --dry-run  # solo consola, sin tocar la base

La lógica, y el chequeo de que se haya guardado algo, está en populate_common.py.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from populate_common import FRESH_AND_STAPLES, main  # noqa: E402
from app.scrapers.carrefour import CarrefourScraper  # noqa: E402

CATEGORIES = {
    "Lácteos":              ["leche", "yogur", "queso", "manteca"],
    "Bebidas":              ["gaseosa", "agua", "jugo", "cerveza"],
    "Aceites y Condimentos":["aceite", "vinagre", "mayonesa"],
    "Limpieza":             ["detergente", "lavandina", "suavizante"],
    "Higiene":              ["shampoo", "jabon", "pasta dental"],
    "Alimentos básicos":    ["arroz", "fideos", "harina", "azucar"],
    "Snacks":               ["galletitas", "chocolate", "caramelos", "barra proteica"],
    "Desayuno":               ["cafe", "café", "yerba mate"],
    "Mascotas":             ["alimento perro", "alimento gato", "piedras gato"],
    "Bebés":                ["pañales", "toallitas humedas"],
    "Carnes":               ["carne vacuna", "pollo", "milanesas"],
    "Congelados":           ["hamburguesas", "nuggets", "papas congeladas"],
    "Electro":              ["pava electrica", "licuadora", "tostadora"],
}


# Productos frescos y de despensa que usa el cruce INDEC vs. supermercados
CATEGORIES.update(FRESH_AND_STAPLES)


if __name__ == "__main__":
    sys.exit(main("Carrefour", CarrefourScraper, CATEGORIES))
