"""
Cartera real: lectura del ledger de operaciones del proyecto swingTrade.

El archivo (CSV) vive fuera de este repo y no se versiona: solo se lee en runtime
desde SWINGTRADE_LEDGER_PATH. Si no existe, el endpoint responde 404 con un
mensaje claro en vez de romper.
"""
import csv
import hmac
import json
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel

from app.config.settings import settings

router = APIRouter()


class PortfolioTrade(BaseModel):
    id: str
    ticker: str
    descripcion: str
    nominales: float
    moneda: str
    origen: str
    precio_compra: float
    fecha_compra: str
    estado: str
    precio_venta: Optional[float] = None
    fecha_venta: Optional[str] = None
    pnl_abs: Optional[float] = None
    pnl_pct: Optional[float] = None
    notas: str = ""
    # Valuación (solo posiciones abiertas, desde el snapshot de swingTrade)
    precio_actual: Optional[float] = None
    valor_actual: Optional[float] = None
    usd_pct: Optional[float] = None
    ccl_pct: Optional[float] = None


class PortfolioSummary(BaseModel):
    open_cost: float
    realized_pnl: float
    open_count: int
    closed_count: int
    open_value: Optional[float] = None
    open_pnl: Optional[float] = None
    open_pnl_pct: Optional[float] = None
    prices_as_of: Optional[str] = None


class PortfolioResponse(BaseModel):
    open: List[PortfolioTrade]
    closed: List[PortfolioTrade]
    summary: PortfolioSummary


def _num(v: str) -> Optional[float]:
    try:
        return float(v) if v not in (None, "") else None
    except ValueError:
        return None


def _load_snapshot() -> dict:
    """{id: fila valuada} de las posiciones abiertas; vacío si no hay snapshot."""
    if not settings.SWINGTRADE_SNAPSHOT_PATH:
        return {}
    path = Path(settings.SWINGTRADE_SNAPSHOT_PATH)
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return {}
    return {str(r.get("id")): r for r in data.get("abiertas", [])}


def _row_to_trade(r: dict) -> PortfolioTrade:
    return PortfolioTrade(
        id=r.get("id", ""),
        ticker=r.get("ticker", ""),
        descripcion=r.get("descripcion", ""),
        nominales=_num(r.get("nominales")) or 0.0,
        moneda=r.get("moneda", ""),
        origen=r.get("origen") or "estrategia",
        precio_compra=_num(r.get("precio_compra")) or 0.0,
        fecha_compra=r.get("fecha_compra", ""),
        estado=r.get("estado", ""),
        precio_venta=_num(r.get("precio_venta")),
        fecha_venta=r.get("fecha_venta") or None,
        pnl_abs=_num(r.get("pnl_abs")),
        pnl_pct=_num(r.get("pnl_pct")),
        notas=r.get("notas", ""),
    )


@router.get("", response_model=PortfolioResponse)
def get_portfolio(x_portfolio_token: str = Header(default="")):
    """Posiciones abiertas y operaciones cerradas del ledger de swingTrade.

    Datos personales: requiere el header X-Portfolio-Token (lo manda el frontend
    desde el servidor, nunca el navegador). Sin PORTFOLIO_TOKEN configurado el
    endpoint no existe (404)."""
    if not settings.PORTFOLIO_TOKEN:
        raise HTTPException(status_code=404, detail="Not Found")
    if not hmac.compare_digest(x_portfolio_token.encode(), settings.PORTFOLIO_TOKEN.encode()):
        raise HTTPException(status_code=401, detail="Token inválido")
    if not settings.SWINGTRADE_LEDGER_PATH or not Path(settings.SWINGTRADE_LEDGER_PATH).is_file():
        raise HTTPException(status_code=404, detail="No se encontró el ledger de la cartera")
    with open(settings.SWINGTRADE_LEDGER_PATH, newline="") as f:
        trades = [_row_to_trade(r) for r in csv.DictReader(f)]
    open_ = [t for t in trades if t.estado == "abierta"]
    snap = _load_snapshot()
    dates = []
    for t in open_:
        v = snap.get(t.id)
        if not v:
            continue
        t.precio_actual = _num(str(v.get("precio_actual", "")))
        t.valor_actual = _num(str(v.get("valor_actual", "")))
        t.pnl_abs = _num(str(v.get("pnl_abs", "")))
        t.pnl_pct = _num(str(v.get("pnl_pct", "")))
        t.usd_pct = _num(str(v.get("usd_pct", "")))
        t.ccl_pct = _num(str(v.get("ccl_pct", "")))
        if v.get("actual_label"):
            dates.append(v["actual_label"])
    valued = [t for t in open_ if t.valor_actual is not None]
    open_value = sum(t.valor_actual for t in valued) if valued else None
    open_pnl = sum(t.pnl_abs or 0.0 for t in valued) if valued else None
    cost_valued = (open_value - open_pnl) if valued else None
    closed = [t for t in trades if t.estado == "cerrada"]
    return PortfolioResponse(
        open=open_,
        closed=closed,
        summary=PortfolioSummary(
            open_cost=sum(t.nominales * t.precio_compra for t in open_),
            realized_pnl=sum(t.pnl_abs or 0.0 for t in closed),
            open_count=len(open_),
            closed_count=len(closed),
            open_value=open_value,
            open_pnl=open_pnl,
            open_pnl_pct=(open_pnl / cost_valued * 100) if cost_valued else None,
            prices_as_of=min(dates) if dates else None,
        ),
    )
