"""Indicatori tecnici su DataFrame OHLCV (colonne Open, High, Low, Close, Volume)."""

from __future__ import annotations

import pandas as pd


def rsi(close: pd.Series, n: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    rs = gain / loss.replace(0, float("nan"))
    out = 100 - 100 / (1 + rs)
    return out.fillna(100.0).where(loss.notna())


def ema(close: pd.Series, n: int) -> pd.Series:
    return close.ewm(span=n, adjust=False).mean()


def macd(close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9):
    line = ema(close, fast) - ema(close, slow)
    sig = line.ewm(span=signal, adjust=False).mean()
    return line, sig, line - sig


def atr(df: pd.DataFrame, n: int = 14) -> pd.Series:
    prev = df["Close"].shift()
    tr = pd.concat(
        [df["High"] - df["Low"], (df["High"] - prev).abs(), (df["Low"] - prev).abs()], axis=1
    ).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()


def bollinger(close: pd.Series, n: int = 20, k: float = 2.0):
    mid = close.rolling(n).mean()
    sd = close.rolling(n).std()
    return mid + k * sd, mid, mid - k * sd


def vwap_giornaliero(df: pd.DataFrame) -> pd.Series:
    """VWAP che riparte ogni giorno. Se il volume manca (indici), usa una media semplice."""
    tipico = (df["High"] + df["Low"] + df["Close"]) / 3
    vol = df["Volume"].fillna(0)
    giorno = df.index.date
    if vol.sum() == 0:
        return tipico.groupby(giorno).expanding().mean().reset_index(level=0, drop=True)
    pv = (tipico * vol).groupby(giorno).cumsum()
    vv = vol.groupby(giorno).cumsum().replace(0, float("nan"))
    return (pv / vv).ffill()


def ricampiona(df: pd.DataFrame, regola: str) -> pd.DataFrame:
    """Da candele a 1 minuto a candele più lunghe (es. '5min', '15min', '1h')."""
    agg = {"Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"}
    return df.resample(regola, label="left", closed="left").agg(agg).dropna(subset=["Close"])


def riepilogo(df: pd.DataFrame) -> dict:
    """Ultimi valori degli indicatori principali su un DataFrame già ricampionato."""
    c = df["Close"]
    m_line, m_sig, m_hist = macd(c)
    b_up, b_mid, b_lo = bollinger(c)
    vw = vwap_giornaliero(df)

    def ultimo(s):
        v = s.iloc[-1] if len(s) else float("nan")
        return None if pd.isna(v) else round(float(v), 2)

    return {
        "chiusura": ultimo(c),
        "rsi14": ultimo(rsi(c)),
        "ema9": ultimo(ema(c, 9)),
        "ema21": ultimo(ema(c, 21)),
        "vwap": ultimo(vw),
        "atr14": ultimo(atr(df)),
        "bollinger_sup": ultimo(b_up),
        "bollinger_med": ultimo(b_mid),
        "bollinger_inf": ultimo(b_lo),
        "macd": ultimo(m_line),
        "macd_segnale": ultimo(m_sig),
        "macd_istogramma": ultimo(m_hist),
    }
