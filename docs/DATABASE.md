# Database Schema

PostgreSQL 15+. Migraciones gestionadas con Alembic.

## Tablas

### products

Catalogo maestro de productos. Un producto = un barcode unico, puede tener precios en multiples supermercados.

| Columna | Tipo | Nullable | Descripcion |
|---|---|---|---|
| id | UUID | PK | Identificador unico |
| name | VARCHAR(255) | No | Nombre original del producto |
| normalized_name | VARCHAR(255) | No | Nombre normalizado para busquedas (lowercase, sin acentos) |
| brand | VARCHAR(100) | Si | Marca |
| category | ENUM ProductCategory | No | Categoria del producto |
| unit | ENUM ProductUnit | No | Unidad de medida (kg, l, unidad, etc.) |
| quantity | VARCHAR(50) | Si | Cantidad (ej: "900", "1.5") |
| description | VARCHAR(500) | Si | Descripcion |
| image_url | VARCHAR(500) | Si | URL de imagen |
| barcode | VARCHAR(50) | Si | EAN/UPC o ID interno prefijado (ej: `la_anonima_12345`) |
| created_at | TIMESTAMP | No | Fecha de creacion |
| updated_at | TIMESTAMP | Si | Ultima actualizacion |

**Indices:** `name`, `normalized_name`, `brand`, `category`, `barcode` (unique)

### price_history

Historial de precios. Cada registro es un precio observado en un momento dado para un producto en un supermercado.

| Columna | Tipo | Nullable | Descripcion |
|---|---|---|---|
| id | UUID | PK | Identificador unico |
| product_id | UUID | No | FK → products.id |
| supermarket | ENUM Supermarket | No | Supermercado |
| price | NUMERIC(10,2) | No | Precio en pesos argentinos |
| was_on_sale | BOOLEAN | No | Si estaba en oferta |
| original_price | NUMERIC(10,2) | Si | Precio original (si en oferta) |
| discount_percentage | NUMERIC(5,2) | Si | Porcentaje de descuento |
| url | VARCHAR(500) | Si | URL del producto en el sitio |
| scraped_at | TIMESTAMP | No | Fecha/hora del scraping |
| in_stock | BOOLEAN | No | Disponibilidad |
| province | VARCHAR(50) | Si | Provincia (ej: "mendoza") |
| city | VARCHAR(100) | Si | Ciudad |
| region | VARCHAR(50) | Si | Region (ej: "cuyo") |
| store_id | VARCHAR(100) | Si | ID de sucursal |
| created_at | TIMESTAMP | No | Fecha de creacion del registro |

**Retencion:** una fila por dia durante 100 dias; entre 100 dias y 1 año, la ultima fila de cada semana; mas viejo, la ultima de cada mes (`app/services/price_history_retention.py`, `scripts/compact_price_history.py`). El workflow `compact-history` corre cada lunes en dry-run y el primer lunes de cada mes borra, guardando antes un respaldo CSV (artefacto de 30 días). Para devolver el espacio a Neon: `vacuum-history`, a mano.

**Indices compuestos:**
- `idx_product_supermarket_date` → (product_id, supermarket, scraped_at)
- `idx_supermarket_date` → (supermarket, scraped_at)
- `idx_price_province_date` → (province, scraped_at)
- `idx_price_region_supermarket` → (region, supermarket)

**Indices simples:** `supermarket`, `scraped_at`, `province`, `region`

### economic_indicators

Indicadores macroeconomicos de Argentina.

| Columna | Tipo | Nullable | Descripcion |
|---|---|---|---|
| id | UUID | PK | Identificador unico |
| indicator_type | ENUM IndicatorType | No | Tipo de indicador |
| value | NUMERIC(15,4) | No | Valor numerico |
| date | DATE | No | Fecha del dato |
| source | ENUM DataSource | No | Fuente de datos |
| category | VARCHAR(100) | Si | Subcategoria (ej: IPC por rubro) |
| created_at | TIMESTAMP | No | Fecha de creacion |

**Tipos de indicador:** `inflation_monthly`, `inflation_yearly`, `dollar_blue`, `dollar_oficial`, `dollar_mep`, `dollar_ccl`, `uva_index`, `plazo_fijo_rate`, `risk_country`, `ipc_category`

**Fuentes:** `argentina_datos`, `datos_gob_ar`, `dolarapi`

### indec_observations

Datos oficiales del INDEC en formato largo: una fila por serie, region, tipo de indicador y periodo. Independiente de `economic_indicators` (que no tiene lugar para region, nivel ni tipo de indicador). La carga es upsert porque el INDEC revisa valores ya publicados.

| Columna | Tipo | Nullable | Descripcion |
|---|---|---|---|
| id | UUID | PK | Identificador unico |
| dataset | VARCHAR(80) | No | Slug del dataset (ej: `ipc_nacional`) |
| classifier | VARCHAR(120) | No | Clasificador (ej: `COICOP Argentina 2019`) |
| level | VARCHAR(60) | No | Nivel (ej: `Division`, `Producto`) |
| series_code | VARCHAR(40) | No | Codigo de serie (ej: `01`, `CBA`) |
| series_name | TEXT | No | Descripcion legible (texto libre del INDEC) |
| region | VARCHAR(40) | No | Region; los datasets sin region se guardan como `Nacional` (el mayorista usa `Total del país`) |
| indicator | VARCHAR(60) | No | Indicador de origen cuando un dataset mezcla varios con los mismos codigos de serie (mayorista: `IPP`, `IPIB`, `IPIM`). `''` en los demas datasets |
| indicator_type | VARCHAR(60) | No | `Indice`, `v_m`, `v_ia`, `v_acum`, `Precio promedio`... |
| unit | TEXT | Si | Unidad de medida (texto libre del INDEC) |
| indicator_description | TEXT | Si | Como leer el valor; en los precios promedio es la unidad de referencia (ej: `Valor por 390 g`). Las filas cargadas antes de existir esta columna se completan con la proxima sincronizacion (ultimos 3 meses) o con `--full` |
| period | DATE | No | Primer dia del mes del dato |
| value | NUMERIC(18,4) | No | Valor |
| notes | TEXT | Si | Observaciones del INDEC |
| ingested_at | TIMESTAMPTZ | No | Cuando se cargo o se modifico por ultima vez (las filas sin cambios no se reescriben) |

**Unicidad:** `uq_indec_observation_key` sobre `(dataset, classifier, level, series_code, region, indicator, indicator_type, period)`. `region` e `indicator` son NOT NULL a proposito: en PostgreSQL dos `NULL` no cuentan como iguales y el upsert duplicaria filas. `indicator` es necesario porque en el mayorista 396 de 604 claves se repetian entre `IPP`, `IPIB` e `IPIM`.

**Indice de lectura:** `ix_indec_observation_lookup` sobre `(dataset, series_code, region, indicator_type, period)`.

**Datasets y cortes** (se definen en `backend/app/services/indec/registry.py`): `ipc_nacional`, `valorizacion_canastas_cba_cbt`, `indice_salarios`, `canasta-crianza` (viene en formato ancho; `reshape.py` la pasa a 12 series: 3 componentes x 4 tramos de edad) y `sipm_precios_mayoristas` (solo el indicador `IPIM`: agro, alimentos y bebidas y nivel general).

## Enums

### Supermarket
`carrefour`, `coto`, `disco`, `atomo`, `vea`, `jumbo`, `dia`, `la_anonima`, `chango_mas`

### ProductCategory
`alimentos`, `bebidas`, `limpieza`, `higiene_personal`, `lacteos`, `carnes`, `frutas_verduras`, `panaderia`, `congelados`, `snacks`, `desayuno`, `otros`

### ProductUnit
`kg`, `g`, `l`, `ml`, `unidad`, `pack`

## Migraciones

```bash
cd backend && source venv/bin/activate

# Aplicar todas
alembic upgrade head

# Nueva migracion
alembic revision --autogenerate -m "descripcion"

# Ver historial
alembic history
```

Cadena actual: `fb80705162b3` → `0f616895f3d4` → `2a4b6c8d0e1f` → `4c6d8e0f1a2b` → `5d7e9f1a3b4c` → `6e8f0a2b4c5d` → `7f9a1b3c5e6d` → `8a0b2c4d6e7f` → `9b1c3d5e7f8a`

## Deduplicacion de productos

Los productos se deuplican por `barcode` (EAN/UPC). Si un scraper encuentra un producto con un barcode existente, reutiliza el `Product` existente y solo agrega un nuevo `PriceHistory`.

Excepcion: La Anonima no expone EAN — usa IDs internos prefijados (`la_anonima_12345`) para evitar colisiones. Estos productos no se comparan cross-market.
