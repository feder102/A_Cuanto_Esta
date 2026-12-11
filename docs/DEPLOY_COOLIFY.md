# Deploy en Coolify (VPS) — precios.vila.ar

Frontend en `https://precios.vila.ar`, API en `https://api.precios.vila.ar`,
Postgres propio en el mismo stack (`docker-compose.yml`).

## 1. DNS
Dos registros A (o uno A + un CNAME) apuntando a la IP del VPS:
`precios.vila.ar` y `api.precios.vila.ar`.

## 2. Crear el recurso en Coolify
1. *New Resource* → repositorio de GitHub `feder102/A_Cuanto_Esta` (público), rama `main`.
2. Build pack: **Docker Compose**, archivo `/docker-compose.yml`.
3. Asignar dominios por servicio: `frontend` → `https://precios.vila.ar`,
   `backend` → `https://api.precios.vila.ar` (Coolify gestiona el certificado).
4. Variables de entorno:
   | Variable | Valor |
   |---|---|
   | `POSTGRES_PASSWORD` | clave larga aleatoria |
   | `SECRET_KEY` | `openssl rand -hex 32` |
   | `VAPID_PUBLIC_KEY` / `VAPID_PRIVATE_KEY` / `VAPID_CLAIMS_EMAIL` | las mismas de `backend/.env` (opcionales: sin ellas no hay push) |
5. *Deploy*. Al arrancar el backend corre `alembic upgrade head`.

> **Esperado en el primer deploy:** sobre una base vacía el backend se reinicia en
> bucle. La migración que agrega el supermercado `ATOMO` usa el valor nuevo del
> enum en la misma transacción y Postgres lo rechaza. No hay que arreglar nada:
> restaurá el dump del paso 3 y el backend arranca (el dump ya trae
> `alembic_version` al día, así que no corre migraciones viejas).

## 3. Migrar los datos desde la base actual
Con el stack levantado (el servicio `db` ya está sano aunque el backend se reinicie):

```bash
# en tu máquina: volcar la base local
pg_dump -Fc --no-owner --no-privileges acuantoesta > acuantoesta.dump

# copiar al VPS y restaurar dentro del contenedor de la base
scp acuantoesta.dump <usuario>@<vps>:/tmp/
ssh <usuario>@<vps>
docker ps --format '{{.Names}}' | grep db      # nombre del contenedor
docker cp /tmp/acuantoesta.dump <contenedor-db>:/tmp/
docker exec <contenedor-db> pg_restore -U acuantoesta -d acuantoesta --clean --if-exists --no-owner /tmp/acuantoesta.dump
rm /tmp/acuantoesta.dump
# reiniciar el backend desde Coolify (o: docker restart <contenedor-backend>)
```

El dump incluye `alembic_version`, así que las migraciones quedan al día.

## 4. Datos económicos y scrapers
Nada corre solo en el VPS todavía (Celery es la Fase 5). Para refrescar
indicadores: `docker exec <contenedor-backend> python scripts/fetch_economic_data.py`.

## 5. /cartera (swingTrade) — opcional y protegida
La cartera lee archivos de swingTrade que el compose monta de solo lectura desde
`/opt/swingTrade/reports/paper` (hace falta que swingTrade viva en el mismo VPS).
Queda **desactivada** (el endpoint responde 404) hasta que definas en Coolify:

| Variable | Valor |
|---|---|
| `PORTFOLIO_TOKEN` | `openssl rand -hex 24` (el mismo para backend y frontend; el compose ya lo pasa) |
| `CARTERA_USER` | usuario para entrar a `/cartera` |
| `CARTERA_PASSWORD` | clave larga aleatoria |

- `https://precios.vila.ar/cartera` pide usuario y clave (Basic Auth).
- La página consulta `/api/cartera`, que reenvía al backend por la red interna con el token.
- `https://api.precios.vila.ar/api/v1/portfolio` sin el token responde 401 (y 404 si no hay `PORTFOLIO_TOKEN`).
- Sin `CARTERA_USER`/`CARTERA_PASSWORD` las rutas del frontend responden 404.

Este bloque requiere que el PR de la cartera (#1) esté mergeado.
