"""
Compacta price_history según la política de retención (app/services/price_history_retention.py):
100 días diarios, hasta 1 año una fila por semana, más viejo una fila por mes.

Uso:
    cd backend
    source venv/bin/activate
    python scripts/compact_price_history.py                         # dry-run: solo informa
    python scripts/compact_price_history.py --apply --backup-dir backups/

Sin --apply no se borra nada. Con --apply, cada lote se respalda en un CSV comprimido antes
de eliminarse. Después de borrar mucho conviene un VACUUM (Postgres reutiliza el espacio, pero
solo lo devuelve al sistema operativo con VACUUM FULL).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config.database import SessionLocal
from app.services.price_history_retention import (
    DAILY_RETENTION_DAYS,
    WEEKLY_RETENTION_DAYS,
    compact_price_history,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compactar el historial de precios viejo")
    parser.add_argument("--apply", action="store_true", help="borrar de verdad (por defecto, dry-run)")
    parser.add_argument("--backup-dir", help="carpeta del respaldo CSV (obligatorio con --apply)")
    args = parser.parse_args(argv)

    if args.apply and not args.backup_dir:
        print("ERROR: --apply requiere --backup-dir: no se borra sin respaldo")
        return 1

    session = SessionLocal()
    try:
        result = compact_price_history(session, apply=args.apply, backup_dir=args.backup_dir)
    finally:
        session.close()

    mode = "APLICADO" if args.apply else "DRY-RUN (no se borró nada)"
    print(f"=== Retención de price_history — {mode} ===")
    print(f"Filas de más de {DAILY_RETENTION_DAYS} días examinadas : {result.scanned}")
    print(f"A eliminar (semanal, hasta {WEEKLY_RETENTION_DAYS} días)     : {result.to_delete_weekly}")
    print(f"A eliminar (mensual, más de {WEEKLY_RETENTION_DAYS} días)    : {result.to_delete_monthly}")
    print(f"Total a eliminar                           : {result.to_delete}")
    if args.apply:
        print(f"Eliminadas                                 : {result.deleted}")
        if result.backup_path:
            print(f"Respaldo                                   : {result.backup_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
