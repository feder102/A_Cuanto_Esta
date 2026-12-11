# API Reference

Base URL: `http://localhost:8000/api/v1`

Documentacion interactiva: `http://localhost:8000/docs` (Swagger UI)

---

## Products

### GET /products

Listar productos con paginacion y filtros.

| Parametro | Tipo | Default | Descripcion |
|---|---|---|---|
| skip | int | 0 | Offset para paginacion |
| limit | int | 50 | Max resultados (1-200) |
| category | string | null | Filtrar por categoria (lacteos, bebidas, etc.) |
| search | string | null | Buscar por nombre |

### GET /products/search

Busqueda avanzada con filtros de precio.

| Parametro | Tipo | Default | Descripcion |
|---|---|---|---|
| q | string | **requerido** | Texto a buscar |
| category | string | null | Filtrar por categoria |
| brand | string | null | Filtrar por marca |
| min_price | float | null | Precio minimo |
| max_price | float | null | Precio maximo |
| skip | int | 0 | Offset |
| limit | int | 50 | Max resultados (1-200) |

### GET /products/{product_id}

Detalle de un producto con precios actuales en todos los supermercados.

Incluye `current_prices` (precio mas reciente por supermercado), `lowest_price`, `highest_price` y `price_difference`.

---

## Prices

### GET /products/{product_id}/prices/history

Historial de precios de un producto.

| Parametro | Tipo | Default | Descripcion |
|---|---|---|---|
| supermarket | string | null | Filtrar por supermercado |
| days | int | 30 | Ultimos N dias (0 = sin limite) |

### GET /prices/compare

Comparar precio actual entre supermercados.

| Parametro | Tipo | Default | Descripcion |
|---|---|---|---|
| product_id | UUID | **requerido** | ID del producto |

Respuesta incluye: `prices` por supermercado, `lowest_price`, `highest_price`, `price_difference_percentage`, `best_deal`.

### GET /prices/current

Snapshot de precios actuales (registro mas reciente por producto y supermercado).

| Parametro | Tipo | Default | Descripcion |
|---|---|---|---|
| supermarket | string | null | Filtrar por supermercado |
| category | string | null | Filtrar por categoria |
| skip | int | 0 | Offset |
| limit | int | 100 | Max resultados (1-500) |

---

## Economic

### GET /economic/context

Contexto macroeconomico actual. Devuelve el valor mas reciente de:
- Inflacion mensual y anual
- Dolar blue y oficial
- Indice UVA
- Tasa plazo fijo
- Riesgo pais

### GET /economic/inflation/history

Historial de inflacion.

| Parametro | Tipo | Default | Descripcion |
|---|---|---|---|
| months | int | 12 | Ultimos N meses (1-120) |
| type | string | "monthly" | "monthly" o "yearly" |

---

## INDEC

Datos oficiales del INDEC, guardados en la base propia (`indec_observations`). Se sincronizan a diario con el workflow `indec-sync`. Si el INDEC cae, estos endpoints siguen respondiendo con lo ya guardado.

### GET /indec/series

Observaciones de un dataset, ordenadas por periodo ascendente.

| Parametro | Tipo | Default | Descripcion |
|---|---|---|---|
| dataset | string | (obligatorio) | Slug: `ipc_nacional`, `valorizacion_canastas_cba_cbt`, `indice_salarios` |
| code | string | - | Codigo de serie (ej: `0` Nivel general, `01` Alimentos, `CBA`) |
| region | string | - | `Nacional`, `GBA` (salarios se guarda como `Nacional`) |
| indicator | string | - | `Indice`, `v_m`, `v_ia`, `v_acum`, `Precio promedio`, `CBA`, `CBT`, `ICE` |
| classifier | string | - | Clasificador (ej: `IPC`, `COICOP Argentina 2019`, `CBA y CBT`, `IS 2001`, `CIIU3`) |
| source_indicator | string | - | Indicador de origen cuando el dataset mezcla varios (mayorista: `IPIM`) |
| from / to | date | - | Rango de periodos (`YYYY-MM-DD`, primer dia del mes) |
| limit | int | 1000 | 1-5000 |

Respuesta: lista de `{dataset, classifier, level, series_code, series_name, region, indicator_type, unit, period, value}`.

### GET /indec/overview

Ultimo valor de las series de la pantalla de economia. Cada campo es `{period, value}` o `null` si no hay datos: `ipc_general_mensual`, `ipc_general_interanual`, `ipc_alimentos_mensual`, `ipc_alimentos_interanual`, `cba`, `cbt`, `ice`.

Ademas `food_vs_wages`: `{labels, ipc_alimentos, salarios}` con IPC Alimentos vs. indice de salarios, ambos en base 100 desde el primer periodo comun (ultimos 24 meses), o `null`.

Tambien `wholesale_vs_retail`: `{labels, mayorista_alimentos, ipc_alimentos}` con los precios mayoristas de alimentos y bebidas (IPIM, division 15) vs. IPC Alimentos al consumidor, en base 100 (ultimos 24 meses), o `null`.

Y `child_cost`: `{period, groups}` con el costo mensual de crianza del ultimo periodo; cada grupo es un tramo de edad (`Menor de 1 año`, `1 a 3 años`, `4 a 5 años`, `6 a 12 años`) con `{label, bienes_servicios, cuidado, total}` en pesos, o `null`. Los tramos incompletos se omiten.

### GET /indec/price-reference

Cruce de precios: precio promedio oficial del INDEC (GBA) contra la mediana de los productos equivalentes de los supermercados de la app. Todo se expresa en el tamano de referencia que usa el INDEC (ej: "por 500 g").

- Los productos equivalentes se eligen con reglas explicitas por articulo (`backend/app/services/indec/reference_rules.py`) y se normalizan a precio por kg / litro / unidad.
- Solo cuentan ofertas frescas (ultimas 72 hs), en stock, con precio > 0, de un envase entre 0,5x y 2x el tamano de referencia y con un precio por unidad plausible (0,2x a 5x el del INDEC).
- Un articulo se incluye solo con al menos 3 ofertas validas de 3 supermercados distintos (con 1 o 2 no estaria representado "los supermercados"). Sin datos suficientes devuelve `[]`. El resultado se cachea 30 minutos (1 minuto si esta vacio).
- Cubre 25 articulos candidatos: nalga (unico corte de carne que cumple el criterio) y envasados (azucar, arroz, harina, fideos, leche, aceite, manteca, lavandina, gaseosa cola, galletitas, queso cremoso, yerba, pan lactal, huevos) y frescos por kilo (banana, manzana, naranja, limon, batata, cebolla, papa, tomate, lechuga). Se muestran los que tengan ofertas validas de 3 supermercados. Las demas carnes y los productos de marcas muy diferenciadas (cerveza, champu, panales...) se dejan afuera a proposito: ver `reference_rules.py`.

Respuesta: lista de `{code, label, reference_unit, indec_period, indec_price, ours_median, ours_p25, ours_p75, diff_pct, n_offers, n_products, n_supermarkets}`. `ours_p25`-`ours_p75` es la mitad central de las ofertas y `diff_pct` es una fraccion (0.1 = los supermercados un 10% mas caros que el INDEC).

---

## Analysis

Las ventanas `days` de estos endpoints llegan hasta 100 dias: es lo que el historial conserva con una fila por dia (ver retencion en `docs/DATABASE.md`).

### GET /analysis/price-vs-inflation

Compara la variacion de precio de un producto contra la inflacion acumulada en el mismo periodo.

| Parametro | Tipo | Default | Descripcion |
|---|---|---|---|
| product_id | UUID | **requerido** | ID del producto |
| supermarket | string | **requerido** | Supermercado |
| days | int | 30 | Periodo en dias (1-100) |

Respuesta incluye: `price_change_percent`, `inflation_period_percent`, `comparison` (above/below/equal), `analysis_text`.

---

## Locations

### GET /locations/regions

Lista las 7 regiones de Argentina con sus provincias.

```json
{
  "regions": [
    {
      "code": "cuyo",
      "name": "Cuyo",
      "provinces": [
        {"code": "mendoza", "name": "Mendoza"},
        {"code": "san_juan", "name": "San Juan"},
        {"code": "san_luis", "name": "San Luis"}
      ]
    }
  ]
}
```

### GET /locations/provinces

Lista las 24 provincias con su region primaria.

### GET /locations/coverage

Muestra que regiones y provincias tienen datos de precios en la BD.

```json
{
  "regions_with_data": [{"code": "cuyo", "name": "Cuyo"}],
  "provinces_with_data": [{"code": "mendoza", "name": "Mendoza"}],
  "supermarkets_by_region": {"cuyo": ["atomo"]},
  "stats": {
    "total_records": 5078,
    "records_with_location": 573,
    "coverage_percentage": 11.28
  }
}
```

### GET /locations/prices/by-location

Precios de un producto filtrados por ubicacion.

| Parametro | Tipo | Default | Descripcion |
|---|---|---|---|
| product_id | UUID | **requerido** | ID del producto |
| region | string | null | Filtrar por region (ej: cuyo) |
| province | string | null | Filtrar por provincia (ej: mendoza) |
| supermarket | string | null | Filtrar por supermercado |
| limit | int | 50 | Max resultados (1-100) |

---

## Valores de enums

**Supermarket:** `carrefour`, `coto`, `disco`, `atomo`, `vea`, `jumbo`, `dia`, `la_anonima`, `chango_mas`

**ProductCategory:** `lacteos`, `bebidas`, `alimentos`, `limpieza`, `higiene`, `carnes`, `frutas_verduras`, `panaderia`, `congelados`, `mascotas`, `bebes`, `otros`

**Region:** `amba`, `pampeana`, `cuyo`, `noa`, `nea`, `patagonia`, `centro`
