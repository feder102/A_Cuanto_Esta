import { describe, expect, it } from "vitest";
import { computeUnitPrice } from "./unitPrice";

describe("computeUnitPrice", () => {
  it("devuelve null sin cantidad registrada (la mayoría del catálogo)", () => {
    expect(computeUnitPrice(1000, "kg", null)).toBeNull();
    expect(computeUnitPrice(1000, "kg", "")).toBeNull();
    expect(computeUnitPrice(1000, "kg", "sin número")).toBeNull();
  });

  it("calcula precio por kg y por litro", () => {
    expect(computeUnitPrice(2000, "kg", "2kg")).toEqual({ value: 1000, label: "kg" });
    expect(computeUnitPrice(1500, "l", "1,5L")).toEqual({ value: 1000, label: "L" });
  });

  it("normaliza gramos y mililitros a kg y litros", () => {
    expect(computeUnitPrice(500, "g", "250g")).toEqual({ value: 2000, label: "kg" });
    expect(computeUnitPrice(300, "ml", "500")).toEqual({ value: 600, label: "L" });
  });

  it("por unidad solo si el pack trae más de una", () => {
    expect(computeUnitPrice(1200, "pack", "6")).toEqual({ value: 200, label: "u" });
    expect(computeUnitPrice(1200, "unidad", "1un")).toBeNull();
  });

  it("rechaza cantidades cero o negativas", () => {
    expect(computeUnitPrice(1000, "kg", "0")).toBeNull();
  });
});
