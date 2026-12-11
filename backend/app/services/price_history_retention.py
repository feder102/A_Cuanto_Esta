"""
Retención de price_history: adelgaza el historial viejo para que la base no crezca sin límite.

Cada scraping diario agrega ~7.300 filas (una por producto y supermercado, aunque el precio
no haya cambiado). A ~360 bytes por fila con índices, el plan gratuito de Neon (512 MB)
se llenaría en 3-4 meses. La política, por (producto, supermercado):

    0 a 100 días      una fila por día (no se toca)
    100 días a 1 año  la última fila de cada semana ISO
    más de 1 año      la última fila de cada mes

Por qué no se borran simplemente las filas con precio repetido: `analysis.py` exige precios en
el 70% de los días de la ventana y la frescura (72 h) mira la última fila; ambas se romperían
sin avisar. Y por eso los endpoints de análisis topean `days` en DAILY_RETENTION_DAYS: más allá
de eso ya no hay una fila por día.

La compactación es idempotente (correrla dos veces borra 0 la segunda) y, al aplicar, guarda
cada lote a borrar en un CSV comprimido ANTES de eliminarlo.
"""
import csv
import gzip
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.price_history import PriceHistory
from app.utils.time import utcnow_aware

DAILY_RETENTION_DAYS = 100
WEEKLY_RETENTION_DAYS = 365
DEFAULT_BATCH_SIZE = 5000

BACKUP_COLUMNS = [c.name for c in PriceHistory.__table__.columns]


@dataclass
class CompactionResult:
    scanned: int          # filas con más de DAILY_RETENTION_DAYS días
    to_delete: int        # filas que la política elimina
    to_delete_weekly: int
    to_delete_monthly: int
    deleted: int = 0      # filas realmente borradas (0 en dry-run)
    backup_path: Path | None = None


def _as_utc(ts: datetime) -> datetime:
    # SQLite devuelve datetimes naive aunque la columna sea timezone-aware; en Postgres ya vienen con tz
    return ts.replace(tzinfo=timezone.utc) if ts.tzinfo is None else ts.astimezone(timezone.utc)


def _bucket(ts: datetime, now: datetime) -> tuple:
    """Clave del período en el que se conserva UNA sola fila (la última)."""
    if now - ts > timedelta(days=WEEKLY_RETENTION_DAYS):
        return ("month", ts.year, ts.month)
    iso = ts.isocalendar()
    return ("week", iso.year, iso.week)


def _select_rows_to_delete(session: Session, now: datetime) -> tuple[int, list, int, int]:
    """(filas examinadas, ids a borrar, de ellos semanales, de ellos mensuales)."""
    cutoff = now - timedelta(days=DAILY_RETENTION_DAYS)
    rows = (
        session.query(PriceHistory.id, PriceHistory.product_id, PriceHistory.supermarket, PriceHistory.scraped_at)
        .filter(PriceHistory.scraped_at < cutoff)
        .order_by(PriceHistory.product_id, PriceHistory.supermarket, PriceHistory.scraped_at)
        .yield_per(10_000)
    )

    ids: list = []
    weekly = monthly = scanned = 0
    prev = None  # (id, grupo, bucket) de la fila anterior: se descarta si la siguiente es del mismo período

    def drop(row):
        nonlocal weekly, monthly
        ids.append(row[0])
        if row[2][0] == "week":
            weekly += 1
        else:
            monthly += 1

    for row_id, product_id, supermarket, scraped_at in rows:
        scanned += 1
        group = (product_id, supermarket)
        bucket = _bucket(_as_utc(scraped_at), now)
        if prev is not None and prev[1] == group and prev[2] == bucket:
            drop(prev)
        prev = (row_id, group, bucket)
    return scanned, ids, weekly, monthly


def _write_backup(session: Session, batch: list, path: Path) -> None:
    """Agrega las filas del lote al CSV (un miembro gzip por lote) y lo deja en disco."""
    rows = session.query(PriceHistory).filter(PriceHistory.id.in_(batch)).all()
    is_new = not path.exists()
    with gzip.open(path, "at", newline="") as fh:
        writer = csv.writer(fh)
        if is_new:
            writer.writerow(BACKUP_COLUMNS)
        for r in rows:
            writer.writerow([getattr(r, col) for col in BACKUP_COLUMNS])


def compact_price_history(
    session: Session,
    *,
    now: datetime | None = None,
    apply: bool = False,
    backup_dir: str | Path | None = None,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> CompactionResult:
    """
    Aplica la política de retención. Sin `apply` solo informa (dry-run).
    Con `apply` hace falta `backup_dir`: cada lote se respalda antes de borrarse y se confirma
    por separado, así que una falla a mitad de camino deja un estado consistente y respaldado.
    """
    if apply and backup_dir is None:
        raise ValueError("apply=True requiere backup_dir: no se borra sin respaldo")

    now = now or utcnow_aware()
    scanned, ids, weekly, monthly = _select_rows_to_delete(session, now)
    result = CompactionResult(scanned=scanned, to_delete=len(ids), to_delete_weekly=weekly, to_delete_monthly=monthly)
    if not apply or not ids:
        return result

    directory = Path(backup_dir)
    directory.mkdir(parents=True, exist_ok=True)
    result.backup_path = directory / f"price_history_{now:%Y%m%d_%H%M%S}.csv.gz"

    for start in range(0, len(ids), batch_size):
        batch = ids[start:start + batch_size]
        _write_backup(session, batch, result.backup_path)
        session.query(PriceHistory).filter(PriceHistory.id.in_(batch)).delete(synchronize_session=False)
        session.commit()
        result.deleted += len(batch)
    return result
