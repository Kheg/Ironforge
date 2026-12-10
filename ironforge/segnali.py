"""Riconoscimento dei segnali sull'ultima candela CHIUSA.

Ogni segnale ha una chiave univoca, così il monitor non lo invia due volte.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import pandas as pd

from . import indicatori as ind


@dataclass
class Segnale:
    chiave: str
    tipo: str
    direzione: str  # "rialzo", "ribasso" o "neutro"
    prezzo: float
    candela: str
    testo: str

    def dict(self) -> dict:
        return asdict(self)


def candele_chiuse(df_1m: pd.DataFrame, regola: str, adesso: pd.Timestamp) -> pd.DataFrame:
    """Ricampiona e scarta l'ultima candela se non è ancora chiusa."""
    df = ind.ricampiona(df_1m, regola)
    if len(df) and df.index[-1] + pd.Timedelta(regola) > adesso:
        df = df.iloc[:-1]
    return df


def trova_segnali(df: pd.DataFrame, livelli: dict, param: dict) -> list[Segnale]:
    """df = candele chiuse del timeframe scelto (almeno ~30)."""
    if len(df) < 22:
        return []
    out: list[Segnale] = []
    c, h, l, v = df["Close"], df["High"], df["Low"], df["Volume"]
    cur, prev = df.iloc[-1], df.iloc[-2]
    ts = df.index[-1]
    t = ts.strftime("%H:%M")
    tol = float(param.get("tolleranza_punti", 15))

    def add(tipo, direzione, testo, extra=""):
        out.append(Segnale(f"{ts.isoformat()}|{tipo}|{extra}", tipo, direzione,
                           round(float(cur.Close), 2), t, testo))

    tutti = [("supporto", x) for x in livelli.get("supporti", [])] + \
            [("resistenza", x) for x in livelli.get("resistenze", [])]
    for nome, lv in tutti:
        lv = float(lv)
        if prev.Close <= lv < cur.Close:
            add("rottura_rialzo", "rialzo",
                f"Chiusura {t} sopra {nome} {lv:,.0f} ({cur.Close:,.0f})", lv)
        elif prev.Close >= lv > cur.Close:
            add("rottura_ribasso", "ribasso",
                f"Chiusura {t} sotto {nome} {lv:,.0f} ({cur.Close:,.0f})", lv)
        elif cur.High >= lv and cur.Close < lv - tol and prev.Close < lv:
            add("respinta", "ribasso",
                f"Respinta su {nome} {lv:,.0f}: massimo {cur.High:,.0f}, chiude {cur.Close:,.0f}", lv)
        elif cur.Low <= lv and cur.Close > lv + tol and prev.Close > lv:
            add("tenuta", "rialzo",
                f"Tenuta su {nome} {lv:,.0f}: minimo {cur.Low:,.0f}, chiude {cur.Close:,.0f}", lv)

    media_vol = v.iloc[-21:-1].mean()
    k_vol = float(param.get("volume_spike", 2.5))
    if media_vol and media_vol > 0 and cur.Volume > k_vol * media_vol:
        verso = "rialzo" if cur.Close > cur.Open else "ribasso"
        add("volume", verso,
            f"Volume {cur.Volume / media_vol:.1f}x la media su candela {'verde' if verso == 'rialzo' else 'rossa'} delle {t}")

    a = ind.atr(df).iloc[-2]
    k_atr = float(param.get("candela_grande_atr", 2.0))
    if pd.notna(a) and a > 0 and (cur.High - cur.Low) > k_atr * a:
        verso = "rialzo" if cur.Close > cur.Open else "ribasso"
        add("candela_grande", verso,
            f"Candela {t} da {cur.High - cur.Low:,.0f} punti ({(cur.High - cur.Low) / a:.1f}x ATR)")

    r = ind.rsi(c)
    if pd.notna(r.iloc[-1]) and pd.notna(r.iloc[-2]):
        if r.iloc[-2] < 70 <= r.iloc[-1]:
            add("rsi", "neutro", f"RSI entra in ipercomprato ({r.iloc[-1]:.0f})", "70")
        elif r.iloc[-2] > 30 >= r.iloc[-1]:
            add("rsi", "neutro", f"RSI entra in ipervenduto ({r.iloc[-1]:.0f})", "30")

    vw = ind.vwap_giornaliero(df)
    if vw.index[-1].date() == vw.index[-2].date():
        if prev.Close <= vw.iloc[-2] and cur.Close > vw.iloc[-1]:
            add("vwap", "rialzo", f"Chiusura {t} sopra il VWAP ({vw.iloc[-1]:,.0f})")
        elif prev.Close >= vw.iloc[-2] and cur.Close < vw.iloc[-1]:
            add("vwap", "ribasso", f"Chiusura {t} sotto il VWAP ({vw.iloc[-1]:,.0f})")

    return out


def valore_turbo(indice: float, strike: float, tipo: str, multiplo: float = 0.01,
                 eurusd: float = 1.08) -> dict:
    """Valore intrinseco stimato di un turbo sul Nasdaq-100 (barriera = strike)."""
    long = tipo.lower().startswith("l")
    intrinseco = (indice - strike) if long else (strike - indice)
    valore = max(intrinseco, 0) * multiplo / eurusd
    return {
        "valore_eur": round(valore, 2),
        "distanza_barriera_punti": round(intrinseco, 0),
        "distanza_barriera_pct": round(intrinseco / indice * 100, 2),
        "eur_per_punto": round(multiplo / eurusd, 5),
        "knock_out": intrinseco <= 0,
    }
