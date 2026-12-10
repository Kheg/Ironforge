#!/usr/bin/env python3
"""Controlla il Nasdaq-100 ogni minuto e manda su Telegram i segnali sulle candele chiuse.

Non usa l'AI (a meno che config.yaml -> commento.modo lo chieda): gira gratis.

Uso:
  python3 monitor.py            # ciclo continuo
  python3 monitor.py --una-volta  # un solo controllo (utile da cron o per provare)
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import argparse
import time
import traceback
from datetime import datetime

import pandas as pd

from ironforge import mercato
from ironforge.config import (FUSO, carica_env, config, livelli, registra_segnale,
                              salva_stato, stato)
from ironforge.notifiche import commenta, telegram
from ironforge.quadro import quadro, testo_breve
from ironforge.segnali import candele_chiuse, trova_segnali

FRECCIA = {"rialzo": "🟢", "ribasso": "🔴", "neutro": "⚪"}


def in_orario(m: dict, adesso: datetime) -> bool:
    if adesso.weekday() not in m.get("giorni", [0, 1, 2, 3, 4]):
        return False
    da, a = m.get("orario", ["00:00", "23:59"])
    return da <= adesso.strftime("%H:%M") <= a


def controllo() -> int:
    cfg = config()
    m = cfg["monitor"]
    adesso = datetime.now(FUSO)
    df1, _ = mercato.serie_riferimento()
    df = candele_chiuse(df1, m.get("timeframe", "5min"), pd.Timestamp(adesso))
    segnali = trova_segnali(df, livelli(), m)

    st = stato()
    inviati = set(st.get("inviati", []))
    commenti_ora = [t for t in st.get("commenti", []) if time.time() - t < 3600]
    nuovi = [s for s in segnali if s.chiave not in inviati]

    for s in nuovi:
        registra_segnale(s.dict())
        msg = f"{FRECCIA.get(s.direzione, '')} {s.testo}"
        if in_orario(m, adesso):
            c = cfg.get("commento", {})
            if c.get("modo", "nessuno") != "nessuno" and len(commenti_ora) < c.get("max_per_ora", 4):
                nota = commenta(s.testo, testo_breve(quadro(m.get("timeframe", "5min"))), c)
                if nota:
                    msg += "\n\n" + nota
                    commenti_ora.append(time.time())
            telegram(msg)
        print(adesso.strftime("%H:%M:%S"), msg)
        inviati.add(s.chiave)

    salva_stato({"inviati": sorted(inviati)[-500:], "commenti": commenti_ora,
                 "ultimo_controllo": adesso.isoformat(timespec="seconds")})
    return len(nuovi)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--una-volta", action="store_true")
    args = ap.parse_args()
    carica_env()
    if args.una_volta:
        print(f"{controllo()} nuovi segnali")
        return
    print("Monitor Ironforge avviato. Ctrl+C per fermarlo.")
    while True:
        try:
            controllo()
        except Exception:  # noqa: BLE001 - un errore di rete non deve fermare il monitor
            traceback.print_exc()
        time.sleep(config()["monitor"].get("ogni_secondi", 60))


if __name__ == "__main__":
    main()
