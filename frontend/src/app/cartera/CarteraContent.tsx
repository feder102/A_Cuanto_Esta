"use client";

import { useQuery } from "@tanstack/react-query";
import { getPortfolio } from "@/lib/api";
import { fmtPrice } from "@/components/design/components";
import type { PortfolioTrade } from "@/types";

const th: React.CSSProperties = {
  padding: "12px 16px", color: "var(--fg-3)", fontWeight: 600, fontSize: 11.5,
  letterSpacing: ".06em", textTransform: "uppercase", whiteSpace: "nowrap",
  borderBottom: "1px solid var(--border-strong)",
};
const td: React.CSSProperties = { padding: "14px 16px", borderTop: "1px solid var(--border)", verticalAlign: "top" };
const right: React.CSSProperties = { textAlign: "right", whiteSpace: "nowrap" };

const money = (n: number) => `${n < 0 ? "-" : ""}$${fmtPrice(Math.abs(n))}`;
const pct = (n: number) => `${n > 0 ? "+" : ""}${n.toFixed(2)}%`;
const tone = (v: number | null): string | undefined =>
  v === null || v === 0 ? undefined : v > 0 ? "var(--good)" : "var(--bad)";

function OriginBadge({ origen }: { origen: string }) {
  const strategy = origen === "estrategia";
  return (
    <span
      style={{
        marginLeft: 8, padding: "2px 8px", borderRadius: 6, fontSize: 12, fontWeight: 500,
        background: strategy ? "color-mix(in oklch, var(--primary) 22%, transparent)" : "var(--surface-2)",
        color: strategy ? "var(--primary)" : "var(--fg-3)",
      }}
    >
      {origen}
    </span>
  );
}

function Cell({ top, bottom, topColor, tintBottom = true }: { top: string; bottom?: string; topColor?: string; tintBottom?: boolean }) {
  return (
    <td style={{ ...td, ...right }} className="mono">
      <div style={{ color: topColor }}>{top}</div>
      {bottom && <div style={{ color: tintBottom ? topColor ?? "var(--fg-3)" : "var(--fg-3)", marginTop: 4, fontSize: 13 }}>{bottom}</div>}
    </td>
  );
}

function Ticker({ t }: { t: PortfolioTrade }) {
  return (
    <td style={td}>
      <strong style={{ fontSize: 15 }}>{t.ticker}</strong>
      <OriginBadge origen={t.origen} />
      <div style={{ color: "var(--fg-3)", fontSize: 13.5, marginTop: 4 }}>{t.descripcion}</div>
    </td>
  );
}

function OpenTable({ rows }: { rows: PortfolioTrade[] }) {
  return (
    <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 14.5 }}>
      <thead>
        <tr>
          <th style={{ ...th, textAlign: "left" }}>Ticker</th>
          <th style={{ ...th, ...right }}>Nominales</th>
          <th style={{ ...th, ...right }}>Compra</th>
          <th style={{ ...th, ...right }}>Actual</th>
          <th style={{ ...th, ...right }}>Valor</th>
          <th style={{ ...th, ...right }}>P&amp;L</th>
          <th style={{ ...th, ...right }}>En USD</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((t) => (
          <tr key={t.id}>
            <Ticker t={t} />
            <td style={{ ...td, ...right }} className="mono">{t.nominales}</td>
            <Cell top={`$${fmtPrice(t.precio_compra)}`} bottom={t.fecha_compra} />
            <Cell top={t.precio_actual !== null ? `$${fmtPrice(t.precio_actual)}` : "–"} />
            <Cell top={t.valor_actual !== null ? `$${fmtPrice(t.valor_actual)}` : "–"} />
            <Cell
              top={t.pnl_abs !== null ? money(t.pnl_abs) : "–"}
              bottom={t.pnl_pct !== null ? pct(t.pnl_pct) : undefined}
              topColor={tone(t.pnl_abs)}
            />
            <Cell
              top={t.usd_pct !== null ? pct(t.usd_pct) : "–"}
              bottom={t.ccl_pct !== null ? `CCL ${pct(t.ccl_pct)}` : undefined}
              topColor={tone(t.usd_pct)}
              tintBottom={false}
            />
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function ClosedTable({ rows }: { rows: PortfolioTrade[] }) {
  return (
    <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 14.5 }}>
      <thead>
        <tr>
          <th style={{ ...th, textAlign: "left" }}>Ticker</th>
          <th style={{ ...th, ...right }}>Nominales</th>
          <th style={{ ...th, ...right }}>Compra</th>
          <th style={{ ...th, ...right }}>Venta</th>
          <th style={{ ...th, ...right }}>P&amp;L</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((t) => (
          <tr key={t.id}>
            <Ticker t={t} />
            <td style={{ ...td, ...right }} className="mono">{t.nominales}</td>
            <Cell top={`$${fmtPrice(t.precio_compra)}`} bottom={t.fecha_compra} />
            <Cell
              top={t.precio_venta !== null ? `$${fmtPrice(t.precio_venta)}` : "–"}
              bottom={t.fecha_venta ?? undefined}
            />
            <Cell
              top={t.pnl_abs !== null ? money(t.pnl_abs) : "–"}
              bottom={t.pnl_pct !== null ? pct(t.pnl_pct) : undefined}
              topColor={tone(t.pnl_abs)}
            />
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function Stat({ label, value, sub, color }: { label: string; value: string; sub?: string; color?: string }) {
  return (
    <div>
      <div style={{ color: "var(--fg-3)", fontSize: 12 }}>{label}</div>
      <div className="mono" style={{ fontSize: 26, fontWeight: 600, color }}>{value}</div>
      {sub && <div className="mono" style={{ fontSize: 13, color: color ?? "var(--fg-3)" }}>{sub}</div>}
    </div>
  );
}

export default function CarteraContent() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["portfolio"],
    queryFn: getPortfolio,
    staleTime: 60 * 1000,
  });
  const s = data?.summary;

  return (
    <div className="page page-wide">
      <div style={{ marginBottom: 24 }}>
        <h1>Mi cartera</h1>
        <div style={{ color: "var(--fg-3)", fontSize: 13.5, marginTop: 4 }}>
          Ledger real de swingTrade · solo lectura · en pesos
          {s?.prices_as_of && <> · precios al <strong className="mono">{s.prices_as_of}</strong></>}
        </div>
      </div>

      {isLoading && <p>Cargando…</p>}
      {isError && <p>No se pudo leer la cartera. Revisá que exista el ledger de swingTrade y la variable SWINGTRADE_LEDGER_PATH.</p>}

      {data && s && (
        <>
          <div style={{ display: "flex", gap: 40, flexWrap: "wrap", marginBottom: 28 }}>
            <Stat label="Valor de la cartera abierta" value={s.open_value !== null ? `$${fmtPrice(s.open_value)}` : `$${fmtPrice(s.open_cost)}`} />
            {s.open_pnl !== null && (
              <Stat
                label="P&L no realizado"
                value={money(s.open_pnl)}
                sub={s.open_pnl_pct !== null ? pct(s.open_pnl_pct) : undefined}
                color={tone(s.open_pnl)}
              />
            )}
            <Stat label="P&L realizado" value={money(s.realized_pnl)} color={tone(s.realized_pnl)} />
          </div>

          <h2 style={{ fontSize: 18, marginBottom: 10 }}>Posiciones abiertas ({s.open_count})</h2>
          <div className="card" style={{ overflowX: "auto" }}>
            <OpenTable rows={data.open} />
          </div>

          <h2 style={{ fontSize: 18, margin: "32px 0 10px" }}>Operaciones cerradas ({s.closed_count})</h2>
          <div className="card" style={{ overflowX: "auto" }}>
            <ClosedTable rows={data.closed} />
          </div>
        </>
      )}
    </div>
  );
}
