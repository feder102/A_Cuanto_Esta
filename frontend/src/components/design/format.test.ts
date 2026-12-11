import { afterEach, describe, expect, it, vi } from "vitest";
import { fmtPct, fmtPrice, fmtRelativeTime } from "./components";

describe("fmtPrice (estilo argentino)", () => {
  it("separa miles con punto y usa el signo menos tipográfico", () => {
    expect(fmtPrice(2450)).toBe("2.450");
    expect(fmtPrice(1234567)).toBe("1.234.567");
    expect(fmtPrice(-2450)).toBe("−2.450");
  });
  it("respeta los decimales pedidos", () => {
    expect(fmtPrice(1234.5, { decimals: 2 })).toBe("1.234,50");
  });
});

describe("fmtPct", () => {
  it("convierte fracción a porcentaje con coma y signo +", () => {
    expect(fmtPct(0.123)).toBe("+12,3%");
    expect(fmtPct(-0.05)).toBe("-5,0%");
    expect(fmtPct(0)).toBe("0,0%");
  });
  it("permite quitar el signo y fijar decimales", () => {
    expect(fmtPct(0.1, { sign: false })).toBe("10,0%");
    expect(fmtPct(0.1234, { decimals: 0 })).toBe("+12%");
  });
});

describe("fmtRelativeTime", () => {
  afterEach(() => vi.useRealTimers());
  const at = (msAgo: number) => {
    const now = new Date("2026-12-02T12:00:00Z");
    vi.useFakeTimers();
    vi.setSystemTime(now);
    return new Date(now.getTime() - msAgo).toISOString();
  };
  it("recién, minutos, horas y días (con plural)", () => {
    expect(fmtRelativeTime(at(10_000))).toBe("recién");
    expect(fmtRelativeTime(at(5 * 60_000))).toBe("hace 5 min");
    expect(fmtRelativeTime(at(3 * 3_600_000))).toBe("hace 3 h");
    expect(fmtRelativeTime(at(24 * 3_600_000))).toBe("hace 1 día");
    expect(fmtRelativeTime(at(72 * 3_600_000))).toBe("hace 3 días");
  });
});
