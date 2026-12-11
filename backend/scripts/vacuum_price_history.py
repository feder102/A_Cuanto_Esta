"""
VACUUM FULL de price_history: devuelve al sistema el espacio que dejó la compactación
(scripts/compact_price_history.py). Sin esto, Postgres reutiliza el espacio libre para filas
nuevas pero el tamaño reportado por Neon no baja.

Reescribe la tabla entera: toma un lock exclusivo (la app no puede leer ni escribir
price_history mientras corre, minutos) y necesita espacio temporal de hasta el tamaño de la
tabla. Por eso: correrlo de madrugada, lejos del scraping, y solo cuando haga falta.

Usa DATABASE_URL_UNPOOLED: el pooler de Neon (PgBouncer, modo transacción) no sirve para esto.

Uso:
    cd backend && source venv/bin/activate
    python scripts/vacuum_price_history.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text

from app.config.settings import settings

LOCK_TIMEOUT = "30s"  # si no consigue el lock en 30 s, aborta sin bloquear a la app


def _sizes(conn) -> tuple[str, str]:
    table = conn.execute(text("select pg_size_pretty(pg_total_relation_size('price_history'))")).scalar()
    database = conn.execute(text("select pg_size_pretty(pg_database_size(current_database()))")).scalar()
    return table, database


def main() -> int:
    url = settings.DATABASE_URL_UNPOOLED
    if not url:
        print("ERROR: falta DATABASE_URL_UNPOOLED (el pooler no admite VACUUM FULL)")
        return 1

    engine = create_engine(url)
    # VACUUM no puede correr dentro de una transacción: autocommit
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        table, database = _sizes(conn)
        print(f"Antes   : price_history {table} | base {database}")
        conn.execute(text(f"SET lock_timeout = '{LOCK_TIMEOUT}'"))
        conn.execute(text("VACUUM (FULL, ANALYZE) price_history"))
        table, database = _sizes(conn)
        print(f"Después : price_history {table} | base {database}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
