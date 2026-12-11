"""
Política de retención de price_history (ver app/services/price_history_retention.py).

    0 a 100 días     -> una fila por día (no se toca)
    100 días a 1 año -> la última fila de cada semana ISO
    más de 1 año     -> la última fila de cada mes
"""
import gzip
import uuid
from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker

from app.models.price_history import PriceHistory, Supermarket
from app.models.product import Product, ProductCategory, ProductUnit
from app.services.price_history_retention import (
    DAILY_RETENTION_DAYS,
    compact_price_history,
)

NOW = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Product.__table__.create(engine)
    PriceHistory.__table__.create(engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()


def _product(db, name="Leche"):
    p = Product(name=name, normalized_name=name.lower(), category=ProductCategory.LACTEOS, unit=ProductUnit.KG)
    db.add(p)
    db.commit()
    return p


def _row(db, product, day, supermarket=Supermarket.COTO, price=100):
    """Agrega una fila scrapeada el `day` (date) a las 06:00 UTC."""
    ts = datetime(day.year, day.month, day.day, 6, tzinfo=timezone.utc)
    db.add(PriceHistory(product_id=product.id, supermarket=supermarket, price=price, scraped_at=ts))


def _days(db):
    return sorted(r.scraped_at.date() for r in db.query(PriceHistory).all())


def _ago(days):
    return (NOW - timedelta(days=days)).date()


def test_retention_window_is_100_days():
    assert DAILY_RETENTION_DAYS == 100


def test_recent_rows_are_never_touched_even_with_several_per_day(db):
    p = _product(db)
    for d in range(0, 100):
        _row(db, p, _ago(d))
        _row(db, p, _ago(d), price=101)          # dos corridas el mismo día
    db.commit()

    result = compact_price_history(db, now=NOW)

    assert result.to_delete == 0
    assert db.query(func.count(PriceHistory.id)).scalar() == 200


def test_weekly_tier_keeps_the_last_row_of_each_iso_week(db, tmp_path):
    p = _product(db)
    monday = date.fromisocalendar(2026, 27, 1)        # hace ~154 días
    for i in range(7):
        _row(db, p, monday + timedelta(days=i))
    next_monday = date.fromisocalendar(2026, 28, 1)
    for i in range(3):
        _row(db, p, next_monday + timedelta(days=i))
    db.commit()

    result = compact_price_history(db, now=NOW, apply=True, backup_dir=tmp_path)

    assert _days(db) == [monday + timedelta(days=6), next_monday + timedelta(days=2)]
    assert result.to_delete == 8 and result.deleted == 8


def test_monthly_tier_keeps_the_last_row_of_each_month_beyond_one_year(db, tmp_path):
    p = _product(db)
    for d in (date(2025, 10, 5), date(2025, 10, 12), date(2025, 10, 20), date(2025, 11, 3), date(2025, 11, 10)):
        _row(db, p, d)
    db.commit()

    compact_price_history(db, now=NOW, apply=True, backup_dir=tmp_path)

    assert _days(db) == [date(2025, 10, 20), date(2025, 11, 10)]


def test_each_product_and_supermarket_is_compacted_independently(db, tmp_path):
    a, b = _product(db, "Leche"), _product(db, "Arroz")
    monday = date.fromisocalendar(2026, 27, 1)
    for i in range(3):
        d = monday + timedelta(days=i)
        _row(db, a, d, Supermarket.COTO)
        _row(db, a, d, Supermarket.DISCO)
        _row(db, b, d, Supermarket.COTO)
    db.commit()

    compact_price_history(db, now=NOW, apply=True, backup_dir=tmp_path)

    assert db.query(func.count(PriceHistory.id)).scalar() == 3      # una por (producto, súper)


def test_dry_run_reports_but_does_not_delete(db):
    p = _product(db)
    monday = date.fromisocalendar(2026, 27, 1)
    for i in range(7):
        _row(db, p, monday + timedelta(days=i))
    db.commit()

    result = compact_price_history(db, now=NOW)

    assert result.to_delete == 6 and result.deleted == 0
    assert db.query(func.count(PriceHistory.id)).scalar() == 7


def test_second_run_is_a_noop(db, tmp_path):
    p = _product(db)
    for d in (date(2025, 10, 5), date(2025, 10, 20), date.fromisocalendar(2026, 27, 1), date.fromisocalendar(2026, 27, 5)):
        _row(db, p, d)
    db.commit()

    compact_price_history(db, now=NOW, apply=True, backup_dir=tmp_path)
    again = compact_price_history(db, now=NOW)

    assert again.to_delete == 0


def test_apply_requires_a_backup_dir(db):
    with pytest.raises(ValueError, match="backup"):
        compact_price_history(db, now=NOW, apply=True)


def test_deleted_rows_are_saved_to_a_gzip_csv_backup_batch_by_batch(db, tmp_path):
    p = _product(db)
    monday = date.fromisocalendar(2026, 27, 1)
    for i in range(7):
        _row(db, p, monday + timedelta(days=i), price=100 + i)
    db.commit()

    result = compact_price_history(db, now=NOW, apply=True, backup_dir=tmp_path, batch_size=2)

    assert result.deleted == 6
    files = list(tmp_path.glob("price_history_*.csv.gz"))
    assert len(files) == 1 and result.backup_path == files[0]
    lines = gzip.open(files[0], "rt").read().strip().splitlines()
    assert lines[0].startswith("id,product_id,supermarket,price")
    assert len(lines) == 1 + 6                                          # encabezado + borradas (en 3 lotes)
    assert sum(1 for line in lines if line.startswith("id,")) == 1      # encabezado una sola vez


def test_analysis_endpoints_do_not_allow_windows_longer_than_the_daily_history():
    from app.main import app

    paths = app.openapi()["paths"]
    for path in ("top-movers", "price-index", "category-variation", "price-vs-inflation"):
        params = paths[f"/api/v1/analysis/{path}"]["get"]["parameters"]
        days = next(p for p in params if p["name"] == "days")
        assert days["schema"]["maximum"] == DAILY_RETENTION_DAYS, path
