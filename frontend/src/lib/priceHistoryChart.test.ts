import { describe, expect, it } from "vitest";
import type { PriceHistoryRecord } from "@/types";
import { buildInflationFactors, buildPriceChartData } from "./priceHistoryChart";

const rec = (supermarket: string, scraped_at: string, price: number) =>
  ({ supermarket, scraped_at, price }) as unknown as PriceHistoryRecord;

describe("buildPriceChartData", () => {
  it("sin registros devuelve vacío", () => {
    expect(buildPriceChartData([])).toEqual({ labels: [], series: {} });
  });

  it("se queda con el registro más reciente de cada día", () => {
    const { series } = buildPriceChartData([
      rec("coto", "2026-12-01T06:00:00Z", 100),
      rec("coto", "2026-12-01T18:00:00Z", 110),
    ]);
    expect(series.coto).toEqual([110]);
  });

  it("alinea supermercados: forward-fill de huecos y back-fill antes del primer dato", () => {
    const { labels, series } = buildPriceChartData([
      rec("coto", "2026-12-01T06:00:00Z", 100),
      rec("coto", "2026-12-03T06:00:00Z", 120),
      rec("disco", "2026-12-02T06:00:00Z", 200),
    ]);
    expect(labels).toEqual(["2026-12-01", "2026-12-02", "2026-12-03"]);
    expect(series.coto).toEqual([100, 100, 120]);   // el 2/12 repite el último conocido
    expect(series.disco).toEqual([200, 200, 200]);  // antes y después de su único dato
  });
});

describe("buildInflationFactors", () => {
  it("vacío si no hay días", () => {
    expect(buildInflationFactors([], [{ date: "2026-10-01", value: 2 }])).toEqual([]);
  });

  it("normaliza al mes del primer día (=1) y compone mes a mes", () => {
    const factors = buildInflationFactors(
      ["2026-10-15", "2026-11-15"],
      [{ date: "2026-10-01", value: 2 }, { date: "2026-11-01", value: 3 }],
    );
    expect(factors[0]).toBe(1);
    expect(factors[1]).toBeCloseTo(1.03, 10); // (1,02 × 1,03) / 1,02
  });

  it("mantiene el último factor en un mes sin dato", () => {
    const factors = buildInflationFactors(
      ["2026-10-15", "2026-11-15", "2026-12-15"],
      [{ date: "2026-10-01", value: 2 }, { date: "2026-11-01", value: 3 }],
    );
    expect(factors[2]).toBeCloseTo(factors[1]!, 10);
  });

  it("ordena la inflación aunque llegue desordenada", () => {
    const a = buildInflationFactors(["2026-10-15", "2026-11-15"], [{ date: "2026-11-01", value: 3 }, { date: "2026-10-01", value: 2 }]);
    const b = buildInflationFactors(["2026-10-15", "2026-11-15"], [{ date: "2026-10-01", value: 2 }, { date: "2026-11-01", value: 3 }]);
    expect(a).toEqual(b);
  });
});
