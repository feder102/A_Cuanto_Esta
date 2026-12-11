"""
Pruebas de la deduplicación de productos en BaseScraper y de la limpieza de marcas.

Dos errores reales del scraping diario (2026-11-30), cada uno descartaba el lote entero
de un término de búsqueda:

1. Los productos VTEX SIN código de barras (comunes en frutas y verduras) creaban un
   alias con alias_id = NULL; la columna no admite nulos y la base lo rechazaba.
2. Coto devolvía la marca "1891" como entero y la normalización fallaba
   ("normalize() argument 2 must be str, not int").
"""
from unittest.mock import patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models.product import Product, ProductCategory, ProductUnit
from app.models.product_alias import ProductAlias
from app.scrapers.base import BaseScraper
from app.scrapers.coto import CotoScraper
from app.scrapers.utils.normalizer import as_text


class FakeScraper(BaseScraper):
    def scrape(self, **kwargs):
        return 0

    def parse_product(self, raw):
        return raw


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Product.__table__.create(engine)
    ProductAlias.__table__.create(engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()


def _data(name="Banana x kg", url="https://www.carrefour.com.ar/banana-x-kg/p", **extra):
    data = {
        "name": name, "normalized_name": name.lower(), "brand": None,
        "category": ProductCategory.FRUTAS_VERDURAS, "unit": ProductUnit.KG,
        "quantity": None, "image_url": None, "url": url,
    }
    data.update(extra)
    return data


MATCHER = "app.scrapers.base.find_matching_product"


def test_product_without_barcode_gets_an_alias_instead_of_a_null_alias_id(db):
    with patch(MATCHER, return_value=(None, 0.0)):
        product, is_new = FakeScraper()._get_or_create_product(db, None, "carrefour", _data())
    db.commit()

    alias = db.query(ProductAlias).one()
    assert is_new is True
    assert alias.alias_id                       # antes: None -> NotNullViolation
    assert alias.alias_source == "carrefour"
    assert alias.canonical_product_id == product.id


def test_second_run_reuses_the_alias_and_does_not_duplicate_the_product(db):
    scraper = FakeScraper()
    with patch(MATCHER, return_value=(None, 0.0)) as matcher:
        first, _ = scraper._get_or_create_product(db, None, "carrefour", _data())
        db.commit()
        second, is_new = scraper._get_or_create_product(db, None, "carrefour", _data())

    assert second.id == first.id and is_new is False
    assert db.query(Product).count() == 1
    assert matcher.call_count == 1               # la segunda vez resuelve por alias, sin fuzzy


def test_fuzzy_match_without_barcode_links_the_alias_to_the_existing_product(db):
    existing = Product(name="Banana", normalized_name="banana", category=ProductCategory.FRUTAS_VERDURAS,
                       unit=ProductUnit.KG)
    db.add(existing)
    db.commit()

    with patch(MATCHER, return_value=(existing, 0.93)):
        product, is_new = FakeScraper()._get_or_create_product(db, None, "disco", _data(url="https://disco/banana/p"))
    db.commit()

    assert product.id == existing.id and is_new is False
    alias = db.query(ProductAlias).one()
    assert alias.alias_id and alias.canonical_product_id == existing.id


def test_alias_is_stable_per_url_distinct_across_urls_and_fits_the_column(db):
    long_url = "https://www.carrefour.com.ar/" + "banana-selecciona-" * 12 + "/p"   # > 200 caracteres
    scraper = FakeScraper()
    with patch(MATCHER, return_value=(None, 0.0)):
        scraper._get_or_create_product(db, None, "carrefour", _data(name="A", url=long_url))
        scraper._get_or_create_product(db, None, "carrefour", _data(name="B", url="https://c/b/p"))
    db.commit()

    ids = [a.alias_id for a in db.query(ProductAlias).all()]
    assert len(ids) == 2 and len(set(ids)) == 2
    assert all(len(i) <= 100 for i in ids)       # alias_id es String(100)


def test_internal_barcodes_keep_being_the_alias_id(db):
    # Coto y La Anónima ya mandan un código interno (coto_123): no cambia
    with patch(MATCHER, return_value=(None, 0.0)):
        FakeScraper()._get_or_create_product(db, "coto_123", "coto", _data(barcode="coto_123"))
    db.commit()

    assert db.query(ProductAlias).one().alias_id == "coto_123"


@pytest.mark.parametrize("value, expected", [(1891, "1891"), ("Arcor", "Arcor"), (" Arcor ", "Arcor"),
                                             (None, None), ("", None), ("   ", None)])
def test_as_text_turns_brands_into_clean_strings(value, expected):
    assert as_text(value) == expected


def test_coto_numeric_brand_becomes_a_string():
    raw = {"data": {"sku_display_name": "Chocolate Blanco Tropical Banana Caramelo 1891 90g",
                    "product_list_price": 4000, "product_brand": 1891, "id": "prod123", "store_availability": ["x"]}}

    product = CotoScraper().parse_product(raw)

    assert product["brand"] == "1891"
