"""Dati di mercato gratuiti da Yahoo Finance (yfinance), con una piccola cache.

Ritardi su Yahoo:
  QQQ   tempo reale, anche pre-market (10:00-15:30) e after-hours (22:00-02:00 italiane)
  ^NDX  tempo reale, solo a mercato aperto (15:30-22:00 italiane)
  NQ=F  futures quasi 24 ore, ma con circa 10 minuti di ritardo
Il prezzo di riferimento è espresso in punti Nasdaq-100, come sul grafico eToro/Fineco.
"""

from __future__ import annotations

import time
from datetime import datetime

import pandas as pd

from .config import FUSO, config

_CACHE: dict[tuple, tuple[float, pd.DataFrame]] = {}
TTL_SECONDI = 20


def _scarica_yahoo(ticker: str, periodo: str, intervallo: str, prepost: bool) -> pd.DataFrame:
    import yfinance as yf

    df = yf.Ticker(ticker).history(
        period=periodo, interval=intervallo, prepost=prepost, auto_adjust=False
    )
    if df.empty:
        raise RuntimeError(f"Yahoo non ha restituito dati per {ticker}")
    df = df[["Open", "High", "Low", "Close", "Volume"]].copy()
    df.index = df.index.tz_convert(FUSO)
    return df


# Sostituibile nei test
scarica = _scarica_yahoo


def storico(ticker: str, periodo: str = "5d", intervallo: str = "1m", prepost: bool = True) -> pd.DataFrame:
    chiave = (ticker, periodo, intervallo, prepost)
    ora = time.time()
    if chiave in _CACHE and ora - _CACHE[chiave][0] < TTL_SECONDI:
        return _CACHE[chiave][1]
    df = scarica(ticker, periodo, intervallo, prepost)
    _CACHE[chiave] = (ora, df)
    return df


def rapporto_qqq_ndx() -> float:
    """Quanti punti NDX vale 1 dollaro di QQQ, dall'ultima chiusura comune."""
    ndx = storico("^NDX", "10d", "1d", False)["Close"]
    qqq = storico("QQQ", "10d", "1d", False)["Close"]
    ndx.index = ndx.index.date
    qqq.index = qqq.index.date
    comuni = ndx.index.intersection(qqq.index)
    if len(comuni) == 0:
        raise RuntimeError("impossibile calcolare il rapporto NDX/QQQ")
    d = comuni[-1]
    return float(ndx[d] / qqq[d])


def chiusura_precedente_ndx() -> tuple[float, str]:
    """Ultima chiusura ufficiale del Nasdaq-100 prima di oggi (data italiana)."""
    d = storico("^NDX", "10d", "1d", False)["Close"]
    oggi = datetime.now(FUSO).date()
    d = d[[ts.date() < oggi for ts in d.index]] if len(d) > 1 else d
    return float(d.iloc[-1]), d.index[-1].date().isoformat()


def serie_riferimento(sorgente: str | None = None) -> tuple[pd.DataFrame, str]:
    """Candele a 1 minuto del Nasdaq-100 di riferimento, in punti indice."""
    sorgente = (sorgente or config().get("sorgente", "qqq")).lower()
    if sorgente == "ndx":
        return storico("^NDX", "5d", "1m", False), "^NDX (tempo reale, solo a mercato aperto)"
    if sorgente == "nq":
        return storico("NQ=F", "5d", "1m", True), "NQ=F futures (circa 10 minuti di ritardo)"
    k = rapporto_qqq_ndx()
    q = storico("QQQ", "5d", "1m", True).copy()
    for col in ("Open", "High", "Low", "Close"):
        q[col] = q[col] * k
    return q, f"QQQ convertito in punti NDX (x{k:.3f}), tempo reale con pre/after-market"


def ultimo_prezzo(ticker: str) -> dict:
    df = storico(ticker, "5d", "1m", True)
    giornaliero = storico(ticker, "10d", "1d", False)["Close"]
    oggi = datetime.now(FUSO).date()
    prec = giornaliero[[ts.date() < oggi for ts in giornaliero.index]]
    prec_val = float(prec.iloc[-1]) if len(prec) else float(giornaliero.iloc[0])
    p = float(df["Close"].iloc[-1])
    return {
        "prezzo": round(p, 4),
        "variazione_pct": round((p / prec_val - 1) * 100, 2),
        "ora": df.index[-1].strftime("%d/%m %H:%M"),
    }


def eurusd(predefinito: float = 1.08) -> float:
    """Cambio EUR/USD attuale, con un valore di riserva se Yahoo non risponde."""
    try:
        v = float(ultimo_prezzo("EURUSD=X")["prezzo"])
        return v if 0.8 < v < 1.6 else predefinito
    except Exception:  # noqa: BLE001
        return predefinito
