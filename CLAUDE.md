# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Proyecto

**A Cuanto Está?** — Plataforma de comparación de precios en supermercados argentinos con contexto económico en tiempo real (inflación, dólar, UVA). Proyecto de aprendizaje orientado a web scraping, APIs y full-stack.

## Comandos de desarrollo

### Backend (FastAPI)
```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# Migraciones
alembic upgrade head           # Aplicar todas las migraciones
alembic revision --autogenerate -m "descripción"  # Nueva migración

# Servidor de desarrollo
uvicorn app.main:app --reload

# Tests
pytest                         # Todos los tests (herméticos: SQLite en memoria; fixture `api_client` en tests/conftest.py; un guardia ahí hace fallar cualquier conexión a una base no-SQLite)
pytest tests/test_foo.py       # Un solo archivo
pytest -k "test_nombre"        # Un solo test por nombre
```

### Frontend (React)
```bash
cd frontend
# Gestor de paquetes: pnpm (versión fijada en package.json → "packageManager"); se usa el pnpm global, sin Corepack
pnpm install
pnpm dev         # Servidor desarrollo
pnpm build       # Build producción
pnpm lint        # Lint
pnpm test        # Tests (Vitest; en una ruta sin "?" — ver nota abajo)
pnpm typecheck   # tsc --noEmit
```

## Arquitectura

### Flujo de datos
```
Supermercados (Carrefour, Coto, Disco)
    └── Scrapers (BeautifulSoup4 + Selenium)
            └── Normalización de datos
                    └── PostgreSQL (price_history, products)
                            └── FastAPI REST API
                                    └── React Frontend

APIs externas (ArgentinaDatos, Datos.gob.ar)
    └── services/economic_indicators.py
            └── economic_indicators table → API → Frontend
```

### Backend (`backend/app/`)
- **`api/`** — Routers FastAPI. Cada recurso tiene su propio router.
- **`models/`** — Modelos SQLAlchemy (ORM). Tablas: `products`, `price_history`, `economic_indicators`.
- **`schemas/`** — Schemas Pydantic para validación de request/response.
- **`scrapers/`** — Un scraper por supermercado. Producen datos normalizados con la misma estructura.
  - Qué productos trae cada supermercado lo define su lista de términos de búsqueda en `scripts/populate_<super>_products.py` (máx. 25 productos por término): **ahí se agregan categorías nuevas**. Seis supermercados comparten `COMMON_CATEGORIES` de `scripts/populate_common.py` (Carrefour y Coto suman `FRESH_AND_STAPLES`: los términos de frutas, verduras, huevos, yerba y pan que alimentan el cruce INDEC; un test fija que no se pierdan), y ese módulo también hace fallar el script si no se guarda ningún precio. La Anónima está fuera del workflow diario porque su API devuelve 403 desde GitHub Actions.
- **`services/`** — Lógica de negocio: comparación de precios, integración con APIs económicas, lógica de análisis.
  - `services/indec/` — Ingesta de datos oficiales del INDEC: `client.py` (API paginada con token Bearer `INDEC_API_TOKEN`), `registry.py` (qué datasets y cortes se guardan: **acá se suma un dataset nuevo**), `loader.py` (upsert), `sync.py` (orquestador, usado por `scripts/fetch_indec_data.py` y el workflow `indec-sync`), `queries.py` (lectura para `/api/v1/indec`). Cruce de precios INDEC vs. supermercados: `units.py` (convierte "Valor por 390 g" y tamaños en nombres a kg/litro/unidad), `reference_rules.py` (**acá se suma un artículo al cruce**), `price_reference.py` (lógica pura) y `price_reference_queries.py` (acceso a datos + caché). El token vence el 2027-05-13. Si se agrega un corte nuevo a un dataset que ya tiene datos, correr una vez `fetch_indec_data.py --dataset <slug> --full` (el modo incremental solo mira los últimos 3 meses).
- **`config/`** — Settings via Pydantic BaseSettings leyendo desde `.env`.
- **`utils/`** — Helpers reutilizables (normalización de nombres de productos, etc).

### Base de datos
Ver `docs/DATABASE.md` cuando exista. Las tablas principales son:
- `products` — Catálogo normalizado (un producto puede tener entradas en varios supermercados)
- `price_history` — Historial de precios con timestamp, supermercado y producto. Retención: diario 100 días, semanal hasta 1 año, mensual después (`services/price_history_retention.py`; si se cambia `DAILY_RETENTION_DAYS` cambia el máximo de `days` de `/analysis`)
- `economic_indicators` — Snapshot de indicadores macroeconómicos (inflación, tipos de cambio)

### Automatización
- `ci` — en cada push a `main` y cada pull request: tests del backend y lint, typecheck, tests y build del frontend.
No se usa Celery/Redis: todo corre como workflows de GitHub Actions (`.github/workflows/`) que escriben directo en Neon.
- `scrape-daily` (06:00 UTC) — 8 supermercados; falla si alguno no guarda ningún precio. Comparte grupo de concurrencia con `compact-history`.
- `indec-sync` (09:00 UTC; un paso aparte falla cuando faltan menos de 30 días para que venza el token), `risk-country-daily`, `inflation-daily`, `dollar-6h`, `check-price-alerts` — indicadores y alertas.
- `compact-history` (lunes: dry-run; el primer lunes de cada mes borra con respaldo) y `vacuum-history` (manual, bloquea la tabla) — retención de `price_history`.

## Variables de entorno

Copiar `backend/.env.example` → `backend/.env`. Incluirá al menos:
- `DATABASE_URL` — conexión PostgreSQL
- `REDIS_URL` — para Celery (cuando se implemente)
- Credenciales de APIs externas si requieren auth

## Notas del entorno

- La carpeta local tiene un `?` en el nombre y rompe webpack, Turbopack (fuentes) y Vite: `pnpm build` y `pnpm test` hay que correrlos en una copia sin `?` (`cp -a frontend /tmp/fe && cd /tmp/fe`). Lint y `tsc` funcionan en la ruta real. En CI y en Vercel no pasa.
- `pnpm` es el global de nvm bajo Node 24 (`export PATH="$HOME/.nvm/versions/node/v24.21.0/bin:$PATH"`); no se usa corepack ni se instala pnpm dentro del proyecto.
- `firebase-debug.log` en la raíz es generado por el Firebase MCP Server de Antigravity (IDE). No pertenece al proyecto — debe estar en `.gitignore`.

## Estado actual

En producción: backend FastAPI en Render, frontend Next.js en Vercel, base PostgreSQL en Neon (`DATABASE_URL` con pooler para la app, `DATABASE_URL_UNPOOLED` para Alembic y operaciones con sesión). En producción `/docs`, `/redoc` y `/openapi.json` están ocultos (`ENVIRONMENT=production`).

Hecho: scrapers de 9 supermercados (La Anónima fuera del scraping diario), API REST, frontend, indicadores económicos, datos oficiales del INDEC y cruce de precios con el INDEC (26 artículos), retención de `price_history`, tests herméticos del backend, tests del frontend (Vitest) y CI.

Pendiente: reincorporar La Anónima (hace falta otra red que GitHub Actions), ampliar el cruce INDEC solo si se scrapea más a fondo (los candidatos ya se reevaluaron: ver `reference_rules.py`) y renovar el token del INDEC antes del 2027-05-13 (desde 30 días antes, `indec-sync` falla y GitHub avisa por mail).
