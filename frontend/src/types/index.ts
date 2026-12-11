import { z } from "zod";

// Single Source of Truth Arrays using `as const`
export const SUPERMARKETS = [
  "carrefour",
  "coto",
  "disco",
  "atomo",
  "vea",
  "jumbo",
  "dia",
  "la_anonima",
  "chango_mas",
] as const;

export const PRODUCT_CATEGORIES = [
  "alimentos",
  "bebidas",
  "limpieza",
  "higiene_personal",
  "lacteos",
  "carnes",
  "frutas_verduras",
  "panaderia",
  "congelados",
  "snacks",
  "desayuno",
  "mascotas",
  "bebes",
  "hogar_bazar",
  "farmacia_salud",
  "electro_tecnologia",
  "otros",
] as const;

export const PRODUCT_UNITS = ["kg", "g", "l", "ml", "unidad", "pack"] as const;

// Zod Schemas
export const SupermarketSchema = z.enum(SUPERMARKETS);
export type Supermarket = z.infer<typeof SupermarketSchema>;

export const ProductCategorySchema = z.enum(PRODUCT_CATEGORIES);
export type ProductCategory = z.infer<typeof ProductCategorySchema>;

export const ProductUnitSchema = z.enum(PRODUCT_UNITS);
export type ProductUnit = z.infer<typeof ProductUnitSchema>;

export const ProductSchema = z.object({
  id: z.string(),
  name: z.string(),
  normalized_name: z.string(),
  brand: z.string().nullable().default(null),
  category: ProductCategorySchema,
  unit: ProductUnitSchema,
  quantity: z.string().nullable().default(null),
  description: z.string().nullable().default(null),
  image_url: z.string().nullable().default(null),
  barcode: z.string().nullable().default(null),
  created_at: z.string(),
  updated_at: z.string(),
  full_name: z.string(),
});
export type Product = z.infer<typeof ProductSchema>;

export const CurrentPriceSchema = z.object({
  supermarket: SupermarketSchema,
  price: z.coerce.number(),
  was_on_sale: z.boolean().default(false),
  original_price: z.coerce.number().nullable().default(null),
  discount_percentage: z.coerce.number().nullable().default(null),
  url: z.string().nullable().default(null),
  last_updated: z.string(),
  is_stale: z.boolean().default(false),
  in_stock: z.boolean().default(true),
  product_image_url: z.string().nullable().default(null),
});
export type CurrentPrice = z.infer<typeof CurrentPriceSchema>;

export const PriceHistoryRecordSchema = z.object({
  id: z.string(),
  product_id: z.string(),
  supermarket: SupermarketSchema,
  price: z.coerce.number(),
  was_on_sale: z.boolean().default(false),
  original_price: z.coerce.number().nullable().default(null),
  discount_percentage: z.coerce.number().nullable().default(null),
  url: z.string().nullable().default(null),
  in_stock: z.boolean().default(true),
  scraped_at: z.string(),
});
export type PriceHistoryRecord = z.infer<typeof PriceHistoryRecordSchema>;

export const ProductWithPricesSchema = ProductSchema.extend({
  current_prices: z.array(CurrentPriceSchema).default([]),
  lowest_price: z.number().nullable().default(null),
  highest_price: z.number().nullable().default(null),
  price_difference: z.number().nullable().default(null),
});
export type ProductWithPrices = z.infer<typeof ProductWithPricesSchema>;

export const EconomicContextSchema = z.object({
  inflation_monthly: z.coerce.number().nullable().default(null),
  inflation_yearly: z.coerce.number().nullable().default(null),
  dollar_blue: z.coerce.number().nullable().default(null),
  dollar_oficial: z.coerce.number().nullable().default(null),
  dollar_mayorista: z.coerce.number().nullable().default(null),
  dollar_mep: z.coerce.number().nullable().default(null),
  dollar_ccl: z.coerce.number().nullable().default(null),
  dollar_cripto: z.coerce.number().nullable().default(null),
  dollar_tarjeta: z.coerce.number().nullable().default(null),
  uva_index: z.coerce.number().nullable().default(null),
  plazo_fijo_rate: z.coerce.number().nullable().default(null),
  risk_country: z.coerce.number().nullable().default(null),
  last_updated: z.string(),
  inflation_monthly_change: z.coerce.number().nullable().default(null),
  inflation_monthly_date: z.string().nullable().default(null),
  dollar_blue_change: z.coerce.number().nullable().default(null),
  dollar_oficial_change: z.coerce.number().nullable().default(null),
  dollar_mayorista_change: z.coerce.number().nullable().default(null),
  dollar_mep_change: z.coerce.number().nullable().default(null),
  dollar_ccl_change: z.coerce.number().nullable().default(null),
  dollar_cripto_change: z.coerce.number().nullable().default(null),
  dollar_tarjeta_change: z.coerce.number().nullable().default(null),
  risk_country_change: z.coerce.number().nullable().default(null),
  inflation_ytd: z.coerce.number().nullable().default(null),
});
export type EconomicContext = z.infer<typeof EconomicContextSchema>;

export const LatestPointSchema = z.object({
  period: z.string(),
  value: z.number(),
});
export type LatestPoint = z.infer<typeof LatestPointSchema>;

export const FoodVsWagesSchema = z.object({
  labels: z.array(z.string()),
  ipc_alimentos: z.array(z.number()),
  salarios: z.array(z.number()),
});
export type FoodVsWages = z.infer<typeof FoodVsWagesSchema>;

export const WholesaleVsRetailSchema = z.object({
  labels: z.array(z.string()),
  mayorista_alimentos: z.array(z.number()),
  ipc_alimentos: z.array(z.number()),
});
export type WholesaleVsRetail = z.infer<typeof WholesaleVsRetailSchema>;

export const ChildCostGroupSchema = z.object({
  label: z.string(),
  bienes_servicios: z.number(),
  cuidado: z.number(),
  total: z.number(),
});
export const ChildCostSchema = z.object({
  period: z.string(),
  groups: z.array(ChildCostGroupSchema),
});
export type ChildCost = z.infer<typeof ChildCostSchema>;

// Datos oficiales del INDEC (GET /indec/overview). Todo es opcional: con la
// tabla vacía el backend responde null en cada campo.
export const IndecOverviewSchema = z.object({
  ipc_general_mensual: LatestPointSchema.nullable().default(null),
  ipc_general_interanual: LatestPointSchema.nullable().default(null),
  ipc_alimentos_mensual: LatestPointSchema.nullable().default(null),
  ipc_alimentos_interanual: LatestPointSchema.nullable().default(null),
  cba: LatestPointSchema.nullable().default(null),
  cbt: LatestPointSchema.nullable().default(null),
  ice: LatestPointSchema.nullable().default(null),
  food_vs_wages: FoodVsWagesSchema.nullable().default(null),
  wholesale_vs_retail: WholesaleVsRetailSchema.nullable().default(null),
  child_cost: ChildCostSchema.nullable().default(null),
});
export type IndecOverview = z.infer<typeof IndecOverviewSchema>;

// Cruce de precios (GET /indec/price-reference): precio promedio del INDEC vs.
// la mediana de los productos equivalentes de nuestros supermercados, ambos en
// el tamaño de referencia del INDEC.
export const PriceReferenceItemSchema = z.object({
  code: z.string(),
  label: z.string(),
  reference_unit: z.string(),
  indec_period: z.string(),
  indec_price: z.number(),
  ours_median: z.number(),
  ours_p25: z.number(), // la mitad central de los productos va de p25 a p75
  ours_p75: z.number(),
  diff_pct: z.number(), // fracción: 0.1 = 10% más caro que el INDEC
  n_offers: z.number(),
  n_products: z.number(),
  n_supermarkets: z.number(),
});
export type PriceReferenceItem = z.infer<typeof PriceReferenceItemSchema>;

export const EconomicIndicatorSchema = z.object({
  id: z.string(),
  indicator_type: z.string(),
  value: z.union([z.string(), z.number()]),
  date: z.string(),
  source: z.string(),
  created_at: z.string(),
  updated_at: z.string(),
});
export type EconomicIndicator = z.infer<typeof EconomicIndicatorSchema>;

export const ProductListSchema = z.object({
  items: z.array(ProductWithPricesSchema),
  total: z.number(),
  skip: z.number(),
  limit: z.number(),
  supermarket_counts: z.record(z.string(), z.number()).optional(),
  variation_counts: z.record(z.string(), z.number()).optional(),
});
export type ProductList = z.infer<typeof ProductListSchema>;

export const PriceIndexSchema = z.object({
  avg_change_pct: z.number().nullable(),
  basket_size: z.number(),
  period_days: z.number(),
});
export type PriceIndex = z.infer<typeof PriceIndexSchema>;

export const PriceInflationAnalysisSchema = z.object({
  product_name: z.string(),
  supermarket: SupermarketSchema,
  period_days: z.number(),
  price_start: z.number(),
  price_end: z.number(),
  price_change_percent: z.number(),
  inflation_period_percent: z.number(),
  comparison: z.enum(["above", "below", "equal"]),
  difference_points: z.number(),
  analysis_text: z.string(),
});
export type PriceInflationAnalysis = z.infer<typeof PriceInflationAnalysisSchema>;

export const TopMoverSchema = z.object({
  product_id: z.string(),
  product_name: z.string(),
  change_pct: z.number(),
});
export type TopMover = z.infer<typeof TopMoverSchema>;

export const DiscountCheckSchema = z.object({
  has_active_sale: z.boolean(),
  claimed_original_price: z.number().nullable().default(null),
  claimed_discount_percent: z.number().nullable().default(null),
  real_recent_max_price: z.number().nullable().default(null),
  real_discount_percent: z.number().nullable().default(null),
  is_suspicious: z.boolean().default(false),
  reason: z.string(),
});
export type DiscountCheck = z.infer<typeof DiscountCheckSchema>;

export const ProductCountSchema = z.object({
  count: z.number(),
});
export type ProductCount = z.infer<typeof ProductCountSchema>;

export const PriceAlertApiSchema = z.object({
  id: z.string(),
  product_id: z.string(),
  target_price: z.coerce.number(),
  created_at: z.string(),
  notified_at_price: z.coerce.number().nullable().default(null),
});
export type PriceAlertApi = z.infer<typeof PriceAlertApiSchema>;

export const PortfolioTradeSchema = z.object({
  id: z.string(),
  ticker: z.string(),
  descripcion: z.string(),
  nominales: z.number(),
  moneda: z.string(),
  origen: z.string(),
  precio_compra: z.number(),
  fecha_compra: z.string(),
  estado: z.string(),
  precio_venta: z.number().nullable().default(null),
  fecha_venta: z.string().nullable().default(null),
  pnl_abs: z.number().nullable().default(null),
  pnl_pct: z.number().nullable().default(null),
  notas: z.string().default(""),
  precio_actual: z.number().nullable().default(null),
  valor_actual: z.number().nullable().default(null),
  usd_pct: z.number().nullable().default(null),
  ccl_pct: z.number().nullable().default(null),
});
export type PortfolioTrade = z.infer<typeof PortfolioTradeSchema>;

export const PortfolioSchema = z.object({
  open: z.array(PortfolioTradeSchema),
  closed: z.array(PortfolioTradeSchema),
  summary: z.object({
    open_cost: z.number(),
    realized_pnl: z.number(),
    open_count: z.number(),
    closed_count: z.number(),
    open_value: z.number().nullable().default(null),
    open_pnl: z.number().nullable().default(null),
    open_pnl_pct: z.number().nullable().default(null),
    prices_as_of: z.string().nullable().default(null),
  }),
});
export type Portfolio = z.infer<typeof PortfolioSchema>;
