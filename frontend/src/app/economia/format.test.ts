import { describe, expect, it } from "vitest";
import { fmtPeriod } from "./format";

describe("fmtPeriod", () => {
  it("muestra mes y año en español", () => {
    expect(fmtPeriod("2026-10-01")).toMatch(/oct.*2026/i);
  });

  it("no corre el primer día del mes al mes anterior (UTC, no hora local)", () => {
    const original = process.env.TZ;
    process.env.TZ = "America/Argentina/Buenos_Aires"; // UTC-3: new Date("2026-10-01") sería 30 de septiembre
    try {
      expect(fmtPeriod("2026-10-01")).toMatch(/oct/i);
      expect(fmtPeriod("2026-01-01")).toMatch(/ene.*2026/i);
    } finally {
      process.env.TZ = original;
    }
  });
});
