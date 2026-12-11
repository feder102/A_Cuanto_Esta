"""PriceHistory.is_stale: la columna es timestamptz (aware) en Postgres, pero SQLite devuelve naive."""
from datetime import timedelta, timezone

from app.models.price_history import STALE_THRESHOLD_HOURS, PriceHistory
from app.utils.time import utcnow_aware


def _row(scraped_at):
    return PriceHistory(scraped_at=scraped_at)


def test_recent_aware_price_is_not_stale():
    assert _row(utcnow_aware()).is_stale is False


def test_old_aware_price_is_stale():
    assert _row(utcnow_aware() - timedelta(hours=STALE_THRESHOLD_HOURS + 1)).is_stale is True


def test_naive_datetimes_are_treated_as_utc():
    now_naive = utcnow_aware().astimezone(timezone.utc).replace(tzinfo=None)

    assert _row(now_naive).is_stale is False
    assert _row(now_naive - timedelta(hours=STALE_THRESHOLD_HOURS + 1)).is_stale is True
