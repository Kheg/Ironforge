"""Lettura della configurazione e dei file di stato in dati/."""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

RADICE = Path(__file__).resolve().parent.parent
DATI = RADICE / "dati"
FUSO = ZoneInfo("Europe/Rome")

LIVELLI_PREDEFINITI = {
    "supporti": [26470, 26300, 25990],
    "resistenze": [26780, 27070],
    "nota": "Livelli iniziali: aggiornali chiedendo a Claude o modificando dati/livelli.json",
    "aggiornati": None,
}


def carica_env() -> None:
    """Carica .env (CHIAVE=valore) senza dipendenze esterne."""
    f = RADICE / ".env"
    if not f.exists():
        return
    for riga in f.read_text().splitlines():
        riga = riga.strip()
        if riga and not riga.startswith("#") and "=" in riga:
            k, v = riga.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def config() -> dict:
    with open(RADICE / "config.yaml", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _leggi_json(nome: str, predefinito):
    f = DATI / nome
    if not f.exists():
        return predefinito
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return predefinito


def _scrivi_json(nome: str, dati) -> None:
    DATI.mkdir(exist_ok=True)
    tmp = DATI / (nome + ".tmp")
    tmp.write_text(json.dumps(dati, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(DATI / nome)


def livelli() -> dict:
    return _leggi_json("livelli.json", dict(LIVELLI_PREDEFINITI))


def salva_livelli(supporti: list[float], resistenze: list[float], nota: str = "") -> dict:
    dati = {
        "supporti": sorted({float(x) for x in supporti}, reverse=True),
        "resistenze": sorted({float(x) for x in resistenze}),
        "nota": nota,
        "aggiornati": datetime.now(FUSO).isoformat(timespec="minutes"),
    }
    _scrivi_json("livelli.json", dati)
    return dati


def posizioni() -> list[dict]:
    return _leggi_json("posizioni.json", [])


def salva_posizioni(pos: list[dict]) -> None:
    _scrivi_json("posizioni.json", pos)


def stato() -> dict:
    return _leggi_json("stato_monitor.json", {})


def salva_stato(s: dict) -> None:
    _scrivi_json("stato_monitor.json", s)


def registra_segnale(segnale: dict) -> None:
    DATI.mkdir(exist_ok=True)
    with open(DATI / "segnali.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(segnale, ensure_ascii=False) + "\n")


def ultimi_segnali(n: int = 10) -> list[dict]:
    f = DATI / "segnali.jsonl"
    if not f.exists():
        return []
    righe = f.read_text(encoding="utf-8").splitlines()[-n:]
    out = []
    for r in righe:
        try:
            out.append(json.loads(r))
        except json.JSONDecodeError:
            pass
    return out
