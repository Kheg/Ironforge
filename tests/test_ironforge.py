"""Test con dati simulati: non serve internet."""

import numpy as np
import pandas as pd
import pytest

from ironforge import indicatori as ind
from ironforge import mercato
from ironforge.config import FUSO
from ironforge.segnali import candele_chiuse, trova_segnali, valore_turbo

PARAM = {"tolleranza_punti": 15, "volume_spike": 2.5, "candela_grande_atr": 2.0}


def candele_5m(chiusure, volumi=None, inizio="2026-12-10 15:30"):
    idx = pd.date_range(inizio, periods=len(chiusure), freq="5min", tz=FUSO)
    c = pd.Series(chiusure, index=idx, dtype=float)
    o = c.shift().fillna(c.iloc[0])
    return pd.DataFrame({
        "Open": o, "High": np.maximum(o, c) + 3, "Low": np.minimum(o, c) - 3,
        "Close": c, "Volume": volumi if volumi is not None else [1000] * len(c),
    })


def test_rottura_rialzo():
    chiusure = [26450 + (i % 3) for i in range(30)] + [26510]
    s = trova_segnali(candele_5m(chiusure), {"supporti": [], "resistenze": [26500]}, PARAM)
    assert any(x.tipo == "rottura_rialzo" for x in s)


def test_rottura_ribasso():
    chiusure = [26520 + (i % 3) for i in range(30)] + [26460]
    s = trova_segnali(candele_5m(chiusure), {"supporti": [26470], "resistenze": []}, PARAM)
    assert any(x.tipo == "rottura_ribasso" for x in s)


def test_respinta_su_resistenza():
    df = candele_5m([26700 + (i % 3) for i in range(31)])
    df.iloc[-1, df.columns.get_loc("High")] = 26785
    df.iloc[-1, df.columns.get_loc("Close")] = 26730
    s = trova_segnali(df, {"supporti": [], "resistenze": [26780]}, PARAM)
    assert any(x.tipo == "respinta" for x in s)


def test_volume_e_candela_grande():
    chiusure = [26500 + (i % 3) for i in range(30)] + [26350]
    vol = [1000] * 30 + [5000]
    s = trova_segnali(candele_5m(chiusure, vol), {"supporti": [], "resistenze": []}, PARAM)
    tipi = {x.tipo for x in s}
    assert {"volume", "candela_grande"} <= tipi
    assert all(x.direzione == "ribasso" for x in s if x.tipo == "volume")


def test_nessun_segnale_su_mercato_piatto():
    s = trova_segnali(candele_5m([26500 + (i % 2) for i in range(40)]),
                      {"supporti": [26300], "resistenze": [26800]}, PARAM)
    assert not [x for x in s if x.tipo.startswith("rottura")]


def test_candela_in_corso_scartata():
    idx = pd.date_range("2026-12-10 15:30", periods=12, freq="1min", tz=FUSO)
    df1 = pd.DataFrame({"Open": 1.0, "High": 1.0, "Low": 1.0, "Close": 1.0, "Volume": 1}, index=idx)
    chiuse = candele_chiuse(df1, "5min", pd.Timestamp("2026-12-10 15:42", tz=FUSO))
    assert list(chiuse.index.strftime("%H:%M")) == ["15:30", "15:35"]


def test_rsi_limiti():
    salita = pd.Series(np.arange(100, 140, dtype=float))
    assert ind.rsi(salita).iloc[-1] > 95


def test_valore_turbo():
    v = valore_turbo(26800, 25200, "long", 0.01, 1.08)
    assert v["valore_eur"] == pytest.approx(14.81, abs=0.01)
    s = valore_turbo(26800, 28200, "short", 0.01, 1.08)
    assert s["distanza_barriera_punti"] == 1400
    assert valore_turbo(25100, 25200, "long")["knock_out"]


def test_serie_qqq_convertita(monkeypatch):
    giorni = pd.date_range("2026-12-01", periods=5, freq="D", tz=FUSO)
    minuti = pd.date_range("2026-12-10 10:00", periods=60, freq="1min", tz=FUSO)

    def finto(ticker, periodo, intervallo, prepost):
        if intervallo == "1d":
            base = 26800.0 if ticker == "^NDX" else 650.0
            return pd.DataFrame({"Open": base, "High": base, "Low": base, "Close": base,
                                 "Volume": 0}, index=giorni)
        return pd.DataFrame({"Open": 650.0, "High": 651.0, "Low": 649.0, "Close": 650.0,
                             "Volume": 100}, index=minuti)

    monkeypatch.setattr(mercato, "scarica", finto)
    mercato._CACHE.clear()
    df, fonte = mercato.serie_riferimento("qqq")
    assert df["Close"].iloc[-1] == pytest.approx(26800.0)
    assert "QQQ" in fonte
