#!/usr/bin/env python3
"""Server MCP di Ironforge: dà a Claude Code i dati del Nasdaq-100 in tempo reale.

Claude Code lo avvia da solo quando lo apri nella cartella del progetto (vedi .mcp.json).
Per provarlo a mano:  python3 server_mcp.py   (resta in attesa su stdin)
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from datetime import datetime

import pandas as pd
from mcp.server.mcpserver import MCPServer

from ironforge import indicatori as ind
from ironforge import mercato
from ironforge.config import (FUSO, config, livelli, posizioni, salva_livelli,
                              salva_posizioni, ultimi_segnali)
from ironforge.quadro import quadro
from ironforge.segnali import candele_chiuse, trova_segnali, valore_turbo

server = MCPServer(
    "ironforge",
    instructions=(
        "Dati di mercato gratuiti del Nasdaq-100 (Yahoo Finance) in punti indice, livelli "
        "dell'utente, segnali sulle candele e valore dei suoi turbo. Chiama `quadro` prima di "
        "ogni analisi intraday: i prezzi cambiano di minuto in minuto."
    ),
)

TIMEFRAME = {"1m": "1min", "5m": "5min", "15m": "15min", "30m": "30min", "1h": "1h"}


@server.tool()
def quadro_mercato(timeframe: str = "5m") -> dict:
    """Prezzo attuale del Nasdaq-100, variazione dalla chiusura, massimo/minimo di oggi,
    indicatori (RSI, EMA 9/21, VWAP, ATR, Bollinger, MACD), livelli più vicini e posizioni
    turbo dell'utente con valore stimato. timeframe: 1m, 5m, 15m, 30m, 1h."""
    return quadro(TIMEFRAME.get(timeframe, "5min"))


@server.tool()
def candele(timeframe: str = "5m", numero: int = 24) -> list[dict]:
    """Ultime candele OHLCV del Nasdaq-100 (l'ultima può essere ancora in formazione).
    timeframe: 1m, 5m, 15m, 30m, 1h. numero: massimo 200."""
    df1, _ = mercato.serie_riferimento()
    df = ind.ricampiona(df1, TIMEFRAME.get(timeframe, "5min")).tail(min(numero, 200))
    return [
        {"ora": ts.strftime("%d/%m %H:%M"), "apertura": round(r.Open, 1), "massimo": round(r.High, 1),
         "minimo": round(r.Low, 1), "chiusura": round(r.Close, 1), "volume": int(r.Volume)}
        for ts, r in df.iterrows()
    ]


@server.tool()
def contesto() -> dict:
    """VIX, rendimento a 10 anni, Nvidia, Brent ed EUR/USD con variazione giornaliera."""
    out = {}
    for t, nome in config().get("contesto", {}).items():
        try:
            out[nome] = mercato.ultimo_prezzo(t)
        except Exception as e:  # noqa: BLE001
            out[nome] = f"non disponibile: {e}"
    return out


@server.tool()
def leggi_livelli() -> dict:
    """Supporti e resistenze attualmente monitorati."""
    return livelli()


@server.tool()
def imposta_livelli(supporti: list[float], resistenze: list[float], nota: str = "") -> dict:
    """Sostituisce supporti e resistenze monitorati (in punti Nasdaq-100). Il monitor li usa
    dal controllo successivo. Chiedi conferma all'utente prima di cambiarli."""
    return salva_livelli(supporti, resistenze, nota)


@server.tool()
def segnali(numero: int = 10) -> dict:
    """Ultimi segnali inviati dal monitor e quelli presenti adesso sull'ultima candela
    a 5 minuti chiusa."""
    df1, _ = mercato.serie_riferimento()
    df = candele_chiuse(df1, "5min", pd.Timestamp(datetime.now(FUSO)))
    adesso = [s.dict() for s in trova_segnali(df, livelli(), config()["monitor"])]
    return {"ultima_candela": adesso, "storico_monitor": ultimi_segnali(numero)}


@server.tool()
def turbo(strike: float, tipo: str = "long", prezzo_indice: float | None = None,
          multiplo: float = 0.01) -> dict:
    """Valore stimato di un turbo sul Nasdaq-100 e distanza dalla barriera. Se prezzo_indice
    manca usa il prezzo attuale: utile per 'quanto vale il mio turbo se arriva a X'."""
    if prezzo_indice is None:
        prezzo_indice = float(mercato.serie_riferimento()[0]["Close"].iloc[-1])
    cambio = mercato.eurusd()
    return {"indice": round(prezzo_indice, 1), "eurusd": cambio,
            **valore_turbo(prezzo_indice, strike, tipo, multiplo, cambio)}


@server.tool()
def leggi_posizioni() -> list[dict]:
    """Posizioni turbo aperte salvate dall'utente."""
    return posizioni()


@server.tool()
def imposta_posizioni(posizioni_aperte: list[dict]) -> list[dict]:
    """Sostituisce l'elenco delle posizioni turbo aperte. Ogni elemento: nome, tipo
    ('long'/'short'), strike, quantita, prezzo_carico (euro), multiplo (default 0.01).
    Usa solo dati che l'utente ti ha dato."""
    pulite = []
    for p in posizioni_aperte:
        pulite.append({
            "nome": str(p.get("nome", "")),
            "tipo": str(p["tipo"]).lower(),
            "strike": float(p["strike"]),
            "quantita": int(p.get("quantita", 0)),
            "prezzo_carico": float(p["prezzo_carico"]) if p.get("prezzo_carico") else None,
            "multiplo": float(p.get("multiplo", 0.01)),
        })
    salva_posizioni(pulite)
    return pulite


if __name__ == "__main__":
    server.run()
