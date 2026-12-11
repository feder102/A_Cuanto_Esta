/**
 * Contrato con la API: los fixtures son respuestas REALES de producción (recortadas). Si el
 * backend cambia un campo, o alguien edita un schema de zod, estos tests lo detectan antes de
 * que la pantalla se rompa en silencio. Para refrescarlos: curl a /indec/price-reference,
 * /indec/overview y /economic/context y guardar el JSON en src/__fixtures__/.
 */
import { describe, expect, it } from "vitest";
import economicContext from "../__fixtures__/economic-context.json";
import indecOverview from "../__fixtures__/indec-overview.json";
import priceReference from "../__fixtures__/price-reference.json";
import { EconomicContextSchema, IndecOverviewSchema, PriceReferenceItemSchema } from "./index";

describe("contrato con la API (respuestas reales)", () => {
  it("/indec/price-reference", () => {
    const items = priceReference.map((i) => PriceReferenceItemSchema.parse(i));
    expect(items.length).toBeGreaterThan(0);
    expect(items[0]!.n_supermarkets).toBeGreaterThanOrEqual(3); // el mínimo que exige el backend
  });

  it("/indec/overview", () => {
    const o = IndecOverviewSchema.parse(indecOverview);
    expect(o.ipc_general_mensual?.period).toMatch(/^\d{4}-\d{2}-\d{2}$/);
    expect(o.food_vs_wages?.labels.length).toBe(o.food_vs_wages?.ipc_alimentos.length);
  });

  it("/economic/context (los números llegan como texto y se convierten)", () => {
    const c = EconomicContextSchema.parse(economicContext);
    expect(typeof c.dollar_blue).toBe("number");
    expect(typeof c.inflation_monthly).toBe("number");
  });

  it("un campo obligatorio ausente hace fallar el schema", () => {
    const sinCode: Record<string, unknown> = { ...priceReference[0]! };
    delete sinCode.code;
    expect(PriceReferenceItemSchema.safeParse(sinCode).success).toBe(false);
  });

  it("los datos opcionales faltantes se toleran como null", () => {
    const o = IndecOverviewSchema.parse({});
    expect(o.cba).toBeNull();
    expect(o.child_cost).toBeNull();
  });
});
