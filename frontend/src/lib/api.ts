import axios from "axios";
import { z } from "zod";
import { env } from "@/lib/env";
import {
  EconomicContextSchema,
  EconomicIndicatorSchema,
  IndecOverviewSchema,
  PriceReferenceItemSchema,
  PortfolioSchema,
  PriceHistoryRecordSchema,
  PriceIndexSchema,
  PriceInflationAnalysisSchema,
  ProductCountSchema,
  ProductListSchema,
  ProductWithPricesSchema,
  TopMoverSchema,
  DiscountCheckSchema,
  PriceAlertApiSchema,
  type EconomicContext,
  type IndecOverview,
  type PriceReferenceItem,
  type PriceHistoryRecord,
  type PriceIndex,
  type PriceInflationAnalysis,
  type ProductCategory,
  type ProductCount,
  type ProductList,
  type ProductWithPrices,
  type Supermarket,
  type TopMover,
  type DiscountCheck,
  type PriceAlertApi,
} from "@/types";
import type { Portfolio } from "@/types";
import type { PriceAlert } from "@/lib/priceAlertsContext";

const api = axios.create({
  baseURL: env.NEXT_PUBLIC_API_URL,
});

export async function getProductCount(
  category?: ProductCategory
): Promise<ProductCount> {
  const params = category ? { category } : {};
  const { data } = await api.get("/products/count", { params });
  return ProductCountSchema.parse(data);
}

export type SortOrder = "relevance" | "price_asc" | "price_desc" | "variation";

export async function searchProducts(
  q: string,
  category?: ProductCategory,
  skip = 0,
  limit = 50,
  sort: SortOrder = "relevance",
  priceMin?: number,
  priceMax?: number,
  variationFilter?: "down" | "low" | "high",
  supermarkets?: string[],
  brand?: string,
  onlyOnSale?: boolean,
  onlyInStock?: boolean,
  minDiscount?: number
): Promise<ProductList> {
  const searchParams = new URLSearchParams({
    q,
    limit: String(limit),
    skip: String(skip),
    sort,
  });
  if (category) searchParams.append("category", category);
  if (priceMin !== undefined) searchParams.append("price_min", String(priceMin));
  if (priceMax !== undefined) searchParams.append("price_max", String(priceMax));
  if (variationFilter) searchParams.append("variation_filter", variationFilter);
  if (brand) searchParams.append("brand", brand);
  if (onlyOnSale) searchParams.append("only_on_sale", "true");
  if (onlyInStock) searchParams.append("only_in_stock", "true");
  if (minDiscount !== undefined) searchParams.append("min_discount", String(minDiscount));

  if (supermarkets && supermarkets.length > 0) {
    for (const sm of supermarkets) {
      searchParams.append("supermarkets", sm);
    }
  }

  const { data } = await api.get(`/products/search?${searchParams.toString()}`);
  return ProductListSchema.parse(data);
}

export async function getProductsList(
  category?: ProductCategory,
  limit = 50,
  skip = 0,
  sort: SortOrder = "relevance",
  supermarkets?: string[]
): Promise<ProductList> {
  const params = new URLSearchParams({ limit: String(limit), skip: String(skip), sort });
  if (category) params.append("category", category);
  if (supermarkets && supermarkets.length > 0) {
    for (const sm of supermarkets) params.append("supermarkets", sm);
  }
  const { data } = await api.get(`/products?${params.toString()}`);
  return ProductListSchema.parse(data);
}

export async function getProduct(id: string): Promise<ProductWithPrices> {
  const { data } = await api.get(`/products/${encodeURIComponent(id)}`);
  return ProductWithPricesSchema.parse(data);
}

export async function getProductsBulk(ids: string[]): Promise<ProductWithPrices[]> {
  if (ids.length === 0) return [];
  const params = new URLSearchParams();
  for (const id of ids) params.append("ids", id);
  const { data } = await api.get(`/products/bulk?${params.toString()}`);
  return z.array(ProductWithPricesSchema).parse(data);
}

export async function getPriceHistory(
  productId: string,
  days = 90
): Promise<PriceHistoryRecord[]> {
  try {
    const { data } = await api.get(
      `/products/${encodeURIComponent(productId)}/prices/history?days=${days}`
    );
    return z.array(PriceHistoryRecordSchema).parse(data);
  } catch (err) {
    if (axios.isAxiosError(err) && err.response?.status === 404) {
      return [];
    }
    throw err;
  }
}

export async function getEconomicContext(): Promise<EconomicContext> {
  const { data } = await api.get("/economic/context");
  return EconomicContextSchema.parse(data);
}

export async function getIndecOverview(): Promise<IndecOverview> {
  const { data } = await api.get("/indec/overview");
  return IndecOverviewSchema.parse(data);
}

export async function getIndecPriceReference(): Promise<PriceReferenceItem[]> {
  const { data } = await api.get("/indec/price-reference");
  return z.array(PriceReferenceItemSchema).parse(data);
}

export async function getInflationHistory(
  months = 12,
  type: "monthly" | "yearly" = "monthly"
): Promise<Array<{ date: string; value: number }>> {
  const { data } = await api.get(
    `/economic/inflation/history?months=${months}&type=${type}`
  );
  const parsed = z.array(EconomicIndicatorSchema).parse(data);
  return parsed.map((r) => ({
    date: r.date,
    value: parseFloat(String(r.value)),
  }));
}

const DollarHistorySchema = z.object({
  labels: z.array(z.string()),
  blue: z.array(z.number()),
  oficial: z.array(z.number()),
});

export async function getDollarHistory(months = 6): Promise<{
  labels: string[];
  blue: number[];
  oficial: number[];
}> {
  const { data } = await api.get(`/economic/dollar/history?months=${months}`);
  return DollarHistorySchema.parse(data);
}

export async function getRiskCountryHistory(
  months = 12
): Promise<Array<{ date: string; value: number }>> {
  const { data } = await api.get(`/economic/risk-country/history?months=${months}`);
  const parsed = z.array(EconomicIndicatorSchema).parse(data);
  return parsed.map((r) => ({
    date: r.date,
    value: parseFloat(String(r.value)),
  }));
}

export async function getProductFacets(q?: string): Promise<Record<string, number>> {
  const params: Record<string, string> = {};
  if (q) params.q = q;
  const { data } = await api.get("/products/facets", { params });
  return z.record(z.string(), z.number()).parse(data);
}

export async function getPriceIndex(days = 7): Promise<PriceIndex> {
  const { data } = await api.get("/analysis/price-index", { params: { days } });
  return PriceIndexSchema.parse(data);
}

export async function getCategoryVariation(days = 30): Promise<Record<string, number>> {
  const { data } = await api.get("/analysis/category-variation", { params: { days } });
  return z.record(z.string(), z.number()).parse(data);
}

export async function getPriceVsInflation(
  productId: string,
  supermarket: Supermarket,
  days = 30
): Promise<PriceInflationAnalysis | null> {
  try {
    const { data } = await api.get("/analysis/price-vs-inflation", {
      params: { product_id: productId, supermarket, days },
    });
    return PriceInflationAnalysisSchema.parse(data);
  } catch (err) {
    if (axios.isAxiosError(err) && (err.response?.status === 404 || err.response?.status === 400)) {
      return null;
    }
    throw err;
  }
}

export async function getTopMovers(days = 7, limit = 6): Promise<TopMover[]> {
  const { data } = await api.get("/analysis/top-movers", { params: { days, limit } });
  return z.array(TopMoverSchema).parse(data);
}

export async function getProductSitemapIds(): Promise<{ id: string; updated_at: string }[]> {
  const { data } = await api.get("/products/sitemap-ids");
  return z.array(z.object({ id: z.string(), updated_at: z.string() })).parse(data);
}

export async function getDiscountCheck(
  productId: string,
  supermarket: Supermarket
): Promise<DiscountCheck | null> {
  try {
    const { data } = await api.get("/analysis/discount-check", {
      params: { product_id: productId, supermarket },
    });
    return DiscountCheckSchema.parse(data);
  } catch (err) {
    if (axios.isAxiosError(err) && err.response?.status === 404) {
      return null;
    }
    throw err;
  }
}

function toPriceAlert(a: PriceAlertApi): PriceAlert {
  return {
    id: a.id,
    productId: a.product_id,
    targetPrice: a.target_price,
    createdAt: a.created_at,
    notifiedAtPrice: a.notified_at_price,
  };
}

export async function getVapidPublicKey(): Promise<string> {
  const { data } = await api.get("/push/vapid-public-key");
  return z.object({ public_key: z.string() }).parse(data).public_key;
}

export async function subscribePush(
  subscription: { endpoint: string; keys: { p256dh: string; auth: string } },
  alerts: { product_id: string; target_price: number }[]
): Promise<PriceAlert[]> {
  const { data } = await api.post("/push/subscribe", { subscription, alerts });
  const parsed = z
    .object({ subscription_id: z.string(), alerts: z.array(PriceAlertApiSchema) })
    .parse(data);
  return parsed.alerts.map(toPriceAlert);
}

export async function getPriceAlerts(endpoint: string): Promise<PriceAlert[]> {
  const { data } = await api.get(`/push/alerts?endpoint=${encodeURIComponent(endpoint)}`);
  return z.array(PriceAlertApiSchema).parse(data).map(toPriceAlert);
}

export async function deletePriceAlert(alertId: string): Promise<void> {
  await api.delete(`/push/alerts/${encodeURIComponent(alertId)}`);
}

export async function getPortfolio(): Promise<Portfolio> {
  // Same-origin: pasa por el Basic Auth de /api/cartera, que reenvía al backend con el token
  const { data } = await axios.get("/api/cartera");
  return PortfolioSchema.parse(data);
}
