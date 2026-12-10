#!/usr/bin/env bash
# Installa Ironforge su Linux: ambiente Python, dipendenze, test e (facoltativo) il
# monitor come servizio che parte da solo all'avvio del computer.
#
#   ./installa.sh            -> installa e prova
#   ./installa.sh servizio   -> in più, attiva il monitor come servizio systemd utente
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt
.venv/bin/python -m pytest -q
[ -f .env ] || cp .env.example .env
mkdir -p dati

echo
echo "Prova dati reali:"
.venv/bin/python -c "from ironforge.quadro import quadro, testo_breve; print(testo_breve(quadro()))" \
  || echo "Yahoo non ha risposto: riprova tra poco."

if [ "${1:-}" = "servizio" ]; then
  mkdir -p ~/.config/systemd/user
  cat > ~/.config/systemd/user/ironforge-monitor.service <<EOF
[Unit]
Description=Ironforge, monitor segnali Nasdaq-100
After=network-online.target

[Service]
WorkingDirectory=$PWD
ExecStart=$PWD/.venv/bin/python $PWD/monitor.py
Restart=always
RestartSec=30

[Install]
WantedBy=default.target
EOF
  systemctl --user daemon-reload
  systemctl --user enable --now ironforge-monitor.service
  loginctl enable-linger "$USER" 2>/dev/null || true
  echo "Monitor attivo. Log: journalctl --user -u ironforge-monitor -f"
fi

echo
echo "Fatto. Apri Claude Code qui dentro con:  claude"
