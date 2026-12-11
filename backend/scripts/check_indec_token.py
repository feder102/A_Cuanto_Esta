"""
Avisa con tiempo que el token de la API del INDEC está por vencer.

El cliente ya imprime una advertencia, pero en el log de un job diario que nadie abre. Este
script sale con código 1 cuando faltan menos de WARN_DAYS días (o si el token falta, está
vencido o no se puede leer): GitHub marca el paso como fallido y manda el mail de siempre.
Corre en `indec-sync` como paso aparte, para que un token por vencer no impida sincronizar.

Para renovarlo: pedir un token nuevo al INDEC y cargarlo en backend/.env y en el secret
INDEC_API_TOKEN del repositorio.

Uso:
    cd backend && python scripts/check_indec_token.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config.settings import settings
from app.services.indec.client import token_days_remaining

WARN_DAYS = 30


def main(token: str | None = None) -> int:
    token = settings.INDEC_API_TOKEN if token is None else token
    if not token:
        print("::error::INDEC_API_TOKEN no está configurado")
        return 1

    days = token_days_remaining(token)
    if days is None:
        print("::error::No se pudo leer la fecha de vencimiento de INDEC_API_TOKEN (¿no es un JWT?)")
        return 1
    if days < 0:
        print("::error::El token del INDEC venció: renovarlo en backend/.env y en el secret INDEC_API_TOKEN")
        return 1
    if days < WARN_DAYS:
        print(f"::error::El token del INDEC vence en {days} días: renovarlo en backend/.env y en el secret INDEC_API_TOKEN")
        return 1

    print(f"Token del INDEC vigente: vence en {days} días")
    return 0


if __name__ == "__main__":
    sys.exit(main())
