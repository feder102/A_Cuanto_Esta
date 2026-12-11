"""
Pruebas de la lógica común de los scripts populate_*_products.py.

El scraping de La Anónima devolvía HTTP 403 en cada búsqueda desde junio, guardaba
0 productos y el paso terminaba "exitoso": nadie se enteró en meses. Estas pruebas
fijan que un supermercado que no guarda nada hace fallar el script.
"""
import os
import sys
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
)
import populate_common as pc  # noqa: E402

CATS = {"Lácteos": ["leche", "yogur"], "Bebidas": ["agua"]}


class FakeScraper:
    """scrape() devuelve `new` por término, o lanza para los términos en `fail_on`."""

    def __init__(self, new=3, fail_on=()):
        self.new, self.fail_on, self.calls = new, set(fail_on), []

    def scrape(self, db_session=None, search_terms=None, max_per_term=0):
        self.calls.append((db_session, tuple(search_terms), max_per_term))
        if search_terms[0] in self.fail_on:
            raise RuntimeError("boom")
        return self.new


def _counter(*values):
    it = iter(values)
    return lambda session: next(it)


def test_run_populate_counts_terms_new_products_and_saved_prices():
    scraper, session = FakeScraper(new=3), MagicMock()

    result = pc.run_populate(scraper, CATS, session, max_per_term=25,
                             count_prices=_counter(100, 130), out=lambda *_: None)

    assert (result.terms_total, result.terms_done, result.errors) == (3, 3, 0)
    assert result.total_new == 9
    assert result.prices_saved == 30
    assert all(call[2] == 25 for call in scraper.calls)


def test_run_populate_continues_after_a_term_fails_and_rolls_back():
    scraper, session = FakeScraper(fail_on={"yogur"}), MagicMock()

    result = pc.run_populate(scraper, CATS, session, max_per_term=25,
                             count_prices=_counter(0, 20), out=lambda *_: None)

    assert (result.terms_done, result.errors) == (2, 1)
    session.rollback.assert_called_once()


def test_failure_reason_is_none_for_a_healthy_run():
    result = pc.PopulateResult(terms_total=3, terms_done=3, errors=0, total_new=1, prices_saved=40)
    assert pc.failure_reason(result) is None


def test_failure_reason_when_no_prices_were_saved():
    # el caso de La Anónima: los términos "se procesan" (HTTP 403) pero no se guarda nada
    result = pc.PopulateResult(terms_total=22, terms_done=22, errors=0, total_new=0, prices_saved=0)
    assert "ningún precio" in pc.failure_reason(result)


def test_failure_reason_when_every_term_raised():
    result = pc.PopulateResult(terms_total=3, terms_done=0, errors=3, total_new=0, prices_saved=0)
    assert pc.failure_reason(result) is not None


def _main(label, scraper, argv, counts=(0, 0)):
    with patch.object(pc, "SessionLocal") as session_factory, \
         patch.object(pc, "_count_prices", side_effect=list(counts)):
        code = pc.main(label, lambda: scraper, CATS, argv=argv)
    return code, session_factory


def test_main_returns_1_and_names_the_store_when_nothing_is_saved(capsys):
    code, _ = _main("La Anónima", FakeScraper(new=0), [], counts=(500, 500))

    assert code == 1
    out = capsys.readouterr().out
    assert "ERROR" in out and "La Anónima" in out


def test_main_returns_0_when_prices_are_saved():
    code, _ = _main("Vea", FakeScraper(new=2), [], counts=(500, 560))
    assert code == 0


def test_main_dry_run_never_opens_a_session_and_returns_0():
    scraper = FakeScraper(new=0)

    code, session_factory = _main("Vea", scraper, ["--dry-run"])

    assert code == 0
    session_factory.assert_not_called()
    assert all(call[0] is None for call in scraper.calls)  # db_session=None


def test_main_closes_the_session_even_when_the_run_fails():
    code, session_factory = _main("Vea", FakeScraper(new=0), [], counts=(10, 10))

    assert code == 1
    session_factory.return_value.close.assert_called_once()


def test_common_categories_keep_the_original_terms_and_add_the_fresh_ones():
    # Los 24 términos originales siguen, más 4 de la rama del fork (barra proteica, café,
    # yerba mate); se suma la categoría de frescos y despensa
    original = {t for k, v in pc.COMMON_CATEGORIES.items() if k != "Frescos y despensa" for t in v}
    assert len(original) == 28
    assert {"leche", "arroz", "galletitas", "detergente"} <= original
    assert {"barra proteica", "cafe", "café", "yerba mate"} <= original
    assert pc.MAX_PER_TERM == 25


# Términos que traen los productos que usa el cruce INDEC vs. supermercados. Si se quitan,
# el cruce pierde esos artículos sin ningún error: por eso este test los fija.
FRESH_TERMS = {"banana", "manzana roja", "naranja", "limon", "papa", "cebolla", "tomate x kg",
               "batata", "huevos", "yerba", "pan lactal", "nalga", "lechuga"}


def test_fresh_and_staples_terms_cover_the_cross_price_articles():
    assert set(pc.FRESH_AND_STAPLES["Frescos y despensa"]) == FRESH_TERMS
    assert FRESH_TERMS <= {t for v in pc.COMMON_CATEGORIES.values() for t in v}


SCRIPTS = ["atomo", "carrefour", "chango_mas", "coto", "dia", "disco", "jumbo", "la_anonima", "vea"]
SHARED_LIST = {"atomo", "chango_mas", "dia", "disco", "jumbo", "vea"}


@pytest.mark.parametrize("name", SCRIPTS)
def test_each_populate_script_loads_and_defines_search_terms(name):
    import importlib

    module = importlib.import_module(f"populate_{name}_products")

    assert module.CATEGORIES and all(module.CATEGORIES.values())
    assert callable(module.main)


@pytest.mark.parametrize("name", sorted(SHARED_LIST))
def test_stores_with_the_shared_list_use_the_common_one(name):
    import importlib

    assert importlib.import_module(f"populate_{name}_products").CATEGORIES is pc.COMMON_CATEGORIES


@pytest.mark.parametrize("name", ["carrefour", "coto"])
def test_carrefour_and_coto_also_search_the_fresh_terms(name):
    import importlib

    terms = {t for v in importlib.import_module(f"populate_{name}_products").CATEGORIES.values() for t in v}

    assert FRESH_TERMS <= terms
