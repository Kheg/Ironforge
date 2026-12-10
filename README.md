# Ironforge

Il tuo LangAlpha personale per il Nasdaq-100, a costo zero:

- **Chatta con Claude sui dati live.** Apri Claude Code nella cartella: Claude legge prezzo,
  candele, indicatori, livelli e valore dei tuoi turbo tramite un server MCP locale.
  Usa il tuo abbonamento Pro, senza API a pagamento.
- **Segnali automatici su Telegram.** Un monitor controlla le candele a 5 minuti e ti avvisa
  quando un livello viene rotto, tenuto o respinto, e quando ci sono volumi anomali, candele
  enormi, RSI estremo o incroci del VWAP.
- **Briefing programmato.** Claude Code fa l'analisi del mattino con dati e notizie e ti manda
  la sintesi.

Dati: Yahoo Finance tramite `yfinance`, gratis e senza chiave.

| Sorgente (`config.yaml`) | Ritardo | Orari (ora italiana) |
|---|---|---|
| `qqq` (predefinita) | tempo reale | 10:00–02:00, con pre-market e after-hours |
| `ndx` | tempo reale | 15:30–22:00 |
| `nq` (futures) | circa 10 minuti | quasi 24 ore |

Il prezzo è espresso in punti Nasdaq-100. Può differire di qualche punto dal CFD eToro o dal
sottostante del turbo.

## Installazione (Linux)

```bash
git clone https://github.com/Kheg/Ironforge.git
cd Ironforge
./installa.sh             # ambiente Python, dipendenze, test, prova dati
nano .env                 # facoltativo: token e chat_id del bot Telegram
./installa.sh servizio    # facoltativo: monitor sempre attivo all'avvio del computer
```

Serve Claude Code: `curl -fsSL https://claude.ai/install.sh | bash`, poi `claude` ed entra con
il tuo account Pro.

## Uso

**Parlare con Claude sui dati live**
```bash
cd Ironforge
claude
```
Alla prima apertura Claude Code chiede di approvare il server `ironforge` di `.mcp.json`.
Poi puoi chiedere, per esempio:
- "analisi intraday adesso"
- "com'è la candela a 5 minuti delle 15:35?"
- "quanto vale il mio Long 25200 se arriva a 26.800?"
- "imposta supporti 26.470 e 26.300, resistenze 26.780 e 27.070"
- "salva le posizioni: 21 Long 25200 a 13,06"

**Monitor a mano**
```bash
.venv/bin/python monitor.py --una-volta   # un controllo
.venv/bin/python monitor.py               # ciclo continuo
```
I segnali finiscono anche in `dati/segnali.jsonl`.

**Briefing automatico**
```bash
crontab -e
# lun-ven alle 7:00 e alle 15:00
0 7,15 * * 1-5 /percorso/Ironforge/brief.sh
```

## Commento AI ai segnali (facoltativo)
In `config.yaml`, sezione `commento`:
- `claude`: ogni segnale viene commentato da Claude Code (Haiku). Consuma i limiti Pro, per
  questo c'è un massimo di commenti all'ora.
- `locale`: usa un modello locale con API compatibile OpenAI (koboldcpp su
  `http://localhost:5001/v1`, LM Studio, Ollama).

## Struttura
```
server_mcp.py         server MCP: i tool che Claude usa
monitor.py            segnali e notifiche Telegram
brief.sh              briefing con Claude Code
ironforge/
  mercato.py          dati Yahoo, cache, conversione QQQ → NDX
  indicatori.py       RSI, EMA, VWAP, ATR, Bollinger, MACD
  segnali.py          rotture, tenute, respinte, volumi, candele grandi, turbo
  quadro.py           fotografia del mercato per Claude e per il monitor
config.yaml           sorgente, orari, soglie
dati/                 livelli, posizioni, segnali (non caricati su GitHub)
```

## Avvertenze
Strumento di analisi, non consulenza finanziaria. I dati gratuiti possono avere buchi o
ritardi: prima di un ordine controlla sempre il prezzo sulla piattaforma del broker.
