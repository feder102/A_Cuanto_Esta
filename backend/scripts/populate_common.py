"""
Lógica común de los scripts populate_*_products.py (uno por supermercado).

Los nueve scripts eran copias casi idénticas y ninguno detectaba que no había
guardado nada: La Anónima devolvía HTTP 403 en cada búsqueda desde GitHub Actions,
guardaba 0 productos y el paso terminaba "exitoso" durante meses. Acá vive el
chequeo, una sola vez: si un supermercado no guarda ningún precio, el script sale
con código 1 y el workflow lo marca como fallido.

Cada script solo define su lista de términos y su scraper:

    from populate_common import COMMON_CATEGORIES, main
    if __name__ == "__main__":
        sys.exit(main("Vea", VeaScraper, COMMON_CATEGORIES))

Uso de cualquier script:
    cd backend && source venv/bin/activate
    python scripts/populate_vea_products.py            # guarda en la base
    python scripts/populate_vea_products.py --dry-run  # solo consola, sin tocar la base
"""
import os
import sys
from collections.abc import Callable
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import func  # noqa: E402

from app.config.database import SessionLocal  # noqa: E402
from app.models.price_history import PriceHistory  # noqa: E402

# Máximo de productos que se toman por término de búsqueda. Es lo que limita cuántos
# productos se refrescan por día: cada corrida solo actualiza lo que devuelven estos
# términos, no el catálogo completo.
MAX_PER_TERM = 25

# Frutas, verduras, huevos, yerba, pan y nalga: alimentan el cruce INDEC vs. supermercados
# (`app/services/indec/reference_rules.py`). Son términos SIMPLES a propósito: con el tope
# de MAX_PER_TERM, los primeros resultados ya incluyen el producto fresco ("banana" trae
# "Banana x kg"). "yerba" y no "yerba mate" porque en Vea la segunda no devuelve nada, y
# "tomate x kg" para dejar afuera el tomate en lata. Si se quita alguno, el cruce pierde
# ese artículo sin ningún error (lo fija test_populate_common).
FRESH_AND_STAPLES = {
    "Frescos y despensa": [
        "banana", "manzana roja", "naranja", "limon", "papa", "cebolla",
        "tomate x kg", "batata", "huevos", "yerba", "pan lactal", "nalga", "lechuga",
    ],
}

# Términos de los scrapers de Atomo, Chango Más, Día, Disco, Jumbo y Vea (idénticos).
# Carrefour, Coto y La Anónima definen su propia lista en su script.
COMMON_CATEGORIES = {
    "Lácteos":               ["leche", "yogur", "queso", "manteca"],
    "Bebidas":               ["gaseosa", "agua", "jugo", "cerveza"],
    "Aceites y Condimentos": ["aceite", "vinagre", "mayonesa"],
    "Limpieza":              ["detergente", "lavandina", "suavizante"],
    "Higiene":               ["shampoo", "jabon", "pasta dental"],
    "Alimentos básicos":     ["arroz", "fideos", "harina", "azucar"],
    "Snacks":                ["galletitas", "chocolate", "caramelos", "barra proteica"],
    "Desayuno":                ["cafe", "café", "yerba mate"],
    **FRESH_AND_STAPLES,
}


@dataclass
class PopulateResult:
    terms_total: int
    terms_done: int
    errors: int
    total_new: int       # productos nuevos en el catálogo
    prices_saved: int    # filas nuevas en price_history (una por producto scrapeado)


def _count_prices(session) -> int:
    return session.query(func.count(PriceHistory.id)).scalar()


def failure_reason(result: PopulateResult) -> str | None:
    """
    Por qué la corrida debe considerarse fallida, o None si salió bien.

    Cada producto scrapeado agrega SIEMPRE una fila a price_history (aunque el precio
    no haya cambiado), así que `prices_saved == 0` significa que no se scrapeó nada:
    sitio caído, bloqueo (HTTP 403) o búsquedas que ya no devuelven resultados.
    """
    if result.terms_done == 0:
        return f"ninguno de los {result.terms_total} términos se pudo scrapear"
    if result.prices_saved == 0:
        return (
            f"no se guardó ningún precio ({result.terms_done} términos procesados): "
            "revisá si el sitio bloquea las peticiones (HTTP 403) o cambió su API"
        )
    return None


def run_populate(
    scraper,
    categories: dict[str, list[str]],
    session,
    *,
    max_per_term: int = MAX_PER_TERM,
    count_prices: Callable | None = None,
    out: Callable = print,
) -> PopulateResult:
    """Scrapea cada término guardando en la base. Un término que falla no frena a los demás."""
    count_prices = count_prices or _count_prices  # se resuelve al llamar (no al definir): permite parchearlo
    terms_total = sum(len(terms) for terms in categories.values())
    total_new = terms_done = errors = 0
    prices_before = count_prices(session)

    for category, terms in categories.items():
        out(f"[{category}]")
        for term in terms:
            out(f"  Scrapeando '{term}'...")
            try:
                new = scraper.scrape(db_session=session, search_terms=[term], max_per_term=max_per_term)
                total_new += new
                terms_done += 1
                out(f"  → {new} nuevos productos")
            except Exception as e:  # noqa: BLE001 — un término roto no debe frenar al resto
                out(f"  ERROR: {e}")
                session.rollback()
                errors += 1
        out("")

    return PopulateResult(
        terms_total=terms_total,
        terms_done=terms_done,
        errors=errors,
        total_new=total_new,
        prices_saved=count_prices(session) - prices_before,
    )


def _run_dry(scraper, categories: dict[str, list[str]], max_per_term: int) -> None:
    terms_total = sum(len(terms) for terms in categories.values())
    done = 0
    for category, terms in categories.items():
        print(f"[{category}]")
        for term in terms:
            print(f"  Scrapeando '{term}'...")
            try:
                scraper.scrape(db_session=None, search_terms=[term], max_per_term=max_per_term)
                done += 1
            except Exception as e:  # noqa: BLE001
                print(f"  ERROR en '{term}': {e}")
        print()
    print(f"=== Dry-run completo — {done}/{terms_total} términos procesados ===")


def main(
    label: str,
    scraper_factory: Callable,
    categories: dict[str, list[str]],
    argv: list[str] | None = None,
    *,
    max_per_term: int = MAX_PER_TERM,
) -> int:
    """Corre un script populate. Devuelve 0 si salió bien y 1 si no se guardó nada."""
    argv = sys.argv[1:] if argv is None else argv
    dry_run = "--dry-run" in argv
    scraper = scraper_factory()

    print(f"=== Poblando BD con productos de {label} ===")
    if dry_run:
        print("(modo dry-run — no se guarda en DB)\n")
        _run_dry(scraper, categories, max_per_term)
        return 0
    print()

    session = SessionLocal()
    try:
        result = run_populate(scraper, categories, session, max_per_term=max_per_term)
    finally:
        session.close()

    print("=== Resumen ===")
    print(f"Términos scrapeados  : {result.terms_done}/{result.terms_total}")
    print(f"Nuevos en BD         : {result.total_new}")
    print(f"Precios guardados    : {result.prices_saved}")
    if result.errors:
        print(f"Errores              : {result.errors}")

    reason = failure_reason(result)
    if reason:
        print(f"ERROR: {label}: {reason}")
        return 1
    return 0
