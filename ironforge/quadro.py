"""Fotografia del mercato: prezzo, variazione, indicatori, livelli e posizioni turbo."""

from __future__ import annotations

from datetime import datetime

import pandas as pd

from . import indicatori as ind
from . import mercato
from .config import FUSO, config, livelli, posizioni
from .segnali import candele_chiuse, valore_turbo


def quadro(timeframe: str = "5min") -> dict:
    cfg = config()
    df1, fonte = mercato.serie_riferimento()
    adesso = pd.Timestamp(datetime.now(FUSO))
    df = candele_chiuse(df1, timeframe, adesso)
    prezzo = float(df1["Close"].iloc[-1])
    prec, data_prec = mercato.chiusura_precedente_ndx()
    oggi = df1[df1.index.date == df1.index[-1].date()]

    liv = livelli()
    sopra = sorted([x for x in liv["supporti"] + liv["resistenze"] if x > prezzo])
    sotto = sorted([x for x in liv["supporti"] + liv["resistenze"] if x <= prezzo], reverse=True)

    eurusd = mercato.eurusd()

    pos = []
    for p in posizioni():
        v = valore_turbo(prezzo, p["strike"], p["tipo"], p.get("multiplo", cfg["turbo"]["multiplo"]), eurusd)
        q = p.get("quantita", 0)
        v.update(nome=p.get("nome", f"Turbo {p['tipo']} {p['strike']}"), quantita=q,
                 prezzo_carico=p.get("prezzo_carico"),
                 controvalore_eur=round(v["valore_eur"] * q, 2),
                 esposizione_eur_punto=round(v["eur_per_punto"] * q * (1 if p["tipo"].lower().startswith("l") else -1), 3))
        if p.get("prezzo_carico"):
            v["pl_stimato_eur"] = round((v["valore_eur"] - p["prezzo_carico"]) * q, 2)
        pos.append(v)

    return {
        "ora": df1.index[-1].strftime("%d/%m/%Y %H:%M"),
        "fonte": fonte,
        "prezzo": round(prezzo, 1),
        "chiusura_precedente": round(prec, 1),
        "data_chiusura_precedente": data_prec,
        "variazione_pct": round((prezzo / prec - 1) * 100, 2),
        "massimo_oggi": round(float(oggi["High"].max()), 1),
        "minimo_oggi": round(float(oggi["Low"].min()), 1),
        f"indicatori_{timeframe}": ind.riepilogo(df) if len(df) > 30 else "candele insufficienti",
        "livelli": liv,
        "prossima_resistenza": sopra[0] if sopra else None,
        "prossimo_supporto": sotto[0] if sotto else None,
        "eurusd": eurusd,
        "posizioni_turbo": pos,
    }


def testo_breve(q: dict) -> str:
    return (f"NDX {q['prezzo']:,.0f} ({q['variazione_pct']:+.2f}%) alle {q['ora'][-5:]} | "
            f"min {q['minimo_oggi']:,.0f} max {q['massimo_oggi']:,.0f} | "
            f"supporto {q['prossimo_supporto']} resistenza {q['prossima_resistenza']}")
