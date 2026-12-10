#!/usr/bin/env bash
# Briefing automatico (es. alle 7:00 o prima dell'apertura USA) con Claude Code e il tuo
# abbonamento: legge i dati da Ironforge, cerca le notizie e manda la sintesi su Telegram.
#
# cron:  0 7,15 * * 1-5  /percorso/Ironforge/brief.sh
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
export PATH="$HOME/.local/bin:$PATH"
[ -f .env ] && set -a && . ./.env && set +a

MODELLO="${MODELLO:-sonnet}"
TS=$(date +%Y-%m-%d_%H%M)
mkdir -p report

claude -p --model "$MODELLO" \
  --allowedTools "mcp__ironforge__quadro_mercato,mcp__ironforge__candele,mcp__ironforge__contesto,mcp__ironforge__segnali,WebSearch,WebFetch" \
  "Fai il briefing del Nasdaq-100 seguendo CLAUDE.md: dati attuali dai tool ironforge, \
notizie e calendario di oggi dal web. Chiudi con una riga che inizia con 'SINTESI:'." \
  > "report/brief_$TS.md"

echo "Salvato in report/brief_$TS.md"

SINTESI=$(grep -m1 '^SINTESI:' "report/brief_$TS.md" || echo "Briefing pronto: report/brief_$TS.md")
.venv/bin/python -c "import sys; from ironforge.config import carica_env; from ironforge.notifiche import telegram; carica_env(); telegram(sys.argv[1])" "$SINTESI"
