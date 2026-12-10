"""Notifiche Telegram e commento facoltativo dei segnali (Claude Code o modello locale)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import urllib.parse
import urllib.request


def telegram(testo: str) -> bool:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat = os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        print("[telegram non configurato]", testo)
        return False
    dati = urllib.parse.urlencode({"chat_id": chat, "text": testo[:4000]}).encode()
    try:
        urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", dati, timeout=15)
        return True
    except OSError as e:
        print("[errore telegram]", e)
        return False


ISTRUZIONE = (
    "Sei un analista del Nasdaq-100. In massimo 3 righe in italiano commenta questo segnale "
    "intraday: cosa significa e quale livello conferma o smentisce. Niente consigli di "
    "investimento diretti.\n\n"
)


def commenta(segnale: str, contesto: str, cfg: dict) -> str | None:
    modo = cfg.get("modo", "nessuno")
    prompt = ISTRUZIONE + f"Segnale: {segnale}\n\nContesto:\n{contesto}"
    try:
        if modo == "claude" and shutil.which("claude"):
            r = subprocess.run(
                ["claude", "-p", "--model", cfg.get("claude_modello", "haiku"), prompt],
                capture_output=True, text=True, timeout=120,
            )
            return r.stdout.strip() or None
        if modo == "locale":
            corpo = json.dumps({
                "model": cfg.get("locale_modello", "locale"),
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 200, "temperature": 0.3,
            }).encode()
            req = urllib.request.Request(cfg["locale_url"], corpo,
                                         {"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as resp:
                return json.load(resp)["choices"][0]["message"]["content"].strip()
    except (OSError, subprocess.SubprocessError, KeyError, ValueError) as e:
        print("[commento non disponibile]", e)
    return None
