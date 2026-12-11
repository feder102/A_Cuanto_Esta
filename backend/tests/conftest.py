"""
Fixtures compartidas. `api_client` da un TestClient con la app conectada a una base SQLite en
memoria, ya sembrada (ver `seed_catalog`/`seed_economy`): los tests de API no tocan ninguna
base real y no dependen de qué haya en producción.
"""
from datetime import date, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.config.database import Base, get_db
from app.main import app
from app.models.economic_indicator import DataSource, EconomicIndicator, IndicatorType
from app.models.price_history import PriceHistory, Supermarket
from app.models.product import Product, ProductCategory, ProductUnit
from app.utils.time import utcnow_aware


@event.listens_for(Engine, "do_connect")
def _block_real_databases(dialect, conn_rec, cargs, cparams):
    """
    Guardia: los tests son herméticos. Cualquier conexión que no sea SQLite (por ejemplo la
    DATABASE_URL de producción que hay en backend/.env) falla en vez de leer o escribir datos reales.
    """
    if dialect.name != "sqlite":
        raise RuntimeError(
            "Los tests deben ser herméticos: no pueden conectarse a una base real "
            f"({dialect.name}). Usá SQLite en memoria (fixture api_client o create_engine('sqlite://'))."
        )


def seed_catalog(db) -> dict[str, Product]:
    """4 productos en 3 supermercados: uno en oferta, uno sin stock, varias categorías."""
    def product(name, brand, category, unit):
        p = Product(name=name, normalized_name=name.lower(), brand=brand, category=category, unit=unit)
        db.add(p)
        db.flush()
        return p

    def price(p, supermarket, value, *, on_sale=False, original=None, in_stock=True):
        db.add(PriceHistory(
            product_id=p.id, supermarket=supermarket, price=Decimal(value), scraped_at=utcnow_aware(),
            was_on_sale=on_sale, original_price=Decimal(original) if original else None,
            discount_percentage=Decimal("16.67") if on_sale else None, in_stock=in_stock,
        ))

    perro = product("Alimento para perros Pedigree 3kg", "Pedigree", ProductCategory.MASCOTAS, ProductUnit.KG)
    gato = product("Alimento para gatos Whiskas 1kg", "Whiskas", ProductCategory.MASCOTAS, ProductUnit.KG)
    leche = product("Leche entera La Serenisima 1L", "La Serenisima", ProductCategory.LACTEOS, ProductUnit.L)
    arroz = product("Arroz Gallo 1kg", "Gallo", ProductCategory.ALIMENTOS, ProductUnit.KG)

    price(perro, Supermarket.COTO, "5000", on_sale=True, original="6000")
    price(perro, Supermarket.CARREFOUR, "5200")
    price(gato, Supermarket.COTO, "2000", in_stock=False)
    price(leche, Supermarket.COTO, "1500")
    price(leche, Supermarket.DISCO, "1600")
    price(arroz, Supermarket.CARREFOUR, "1300")
    db.commit()
    return {"perro": perro, "gato": gato, "leche": leche, "arroz": arroz}


def seed_economy(db) -> None:
    """Inflación mensual de 2 meses, interanual, dólar blue de 2 días y riesgo país."""
    today = date.today()
    rows = [
        (IndicatorType.INFLATION_MONTHLY, "2.0", today - timedelta(days=60), DataSource.ARGENTINADATOS),
        (IndicatorType.INFLATION_MONTHLY, "2.5", today - timedelta(days=30), DataSource.ARGENTINADATOS),
        (IndicatorType.INFLATION_YEARLY, "30.0", today - timedelta(days=30), DataSource.ARGENTINADATOS),
        (IndicatorType.DOLLAR_BLUE, "1000", today - timedelta(days=1), DataSource.DOLARAPI),
        (IndicatorType.DOLLAR_BLUE, "1100", today, DataSource.DOLARAPI),
        (IndicatorType.RISK_COUNTRY, "900", today, DataSource.BCRA),
    ]
    for kind, value, day, source in rows:
        db.add(EconomicIndicator(indicator_type=kind, value=Decimal(value), date=day, source=source))
    db.commit()


@pytest.fixture
def api_client():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,  # TestClient corre los requests en otro thread: misma conexión, misma base
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)

    def override_get_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    seed = Session()
    products = seed_catalog(seed)
    seed_economy(seed)
    client = TestClient(app)
    client.products = {k: str(v.id) for k, v in products.items()}  # type: ignore[attr-defined]
    seed.close()
    yield client
    app.dependency_overrides.pop(get_db, None)
    engine.dispose()
