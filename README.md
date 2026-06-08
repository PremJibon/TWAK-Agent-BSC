# TWAK-AGENT v1.0

<div align="center">

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![OpenRouter](https://img.shields.io/badge/OpenRouter-LLM-FF6B35?style=for-the-badge&logo=openai&logoColor=white)
![BSC](https://img.shields.io/badge/BSC-Binance%20Smart%20Chain-F0B90B?style=for-the-badge&logo=binance&logoColor=white)
<br>
![License](https://img.shields.io/badge/license-MIT-blue)
![Status](https://img.shields.io/badge/status-beta-yellow)
[![GitHub](https://img.shields.io/badge/GitHub-PremJibon%2FTWAK--Agent--BSC-181717?logo=github)](https://github.com/PremJibon/TWAK-Agent-BSC)

**Autonomous On-Chain Trading Agent powered by LLM reasoning**

</div>

---

## Overview

TWAK-AGENT is an AI-powered trading agent that reads live market data from CoinMarketCap, reasons through configurable strategies using an LLM (via OpenRouter), and outputs structured trading decisions with built-in risk guardrails.

### How It Works

```
FETCH  ->  ANALYZE  ->  DECIDE  ->  VALIDATE  ->  EXECUTE  ->  LOG
  |          |           |           |           |          |
  |     OpenRouter   BUY/SELL/   Risk       Log to    JSONL
  |     LLM with     HOLD/      Guardrails  terminal   file
  |     RAG context  ROTATE     applied     + dashb.   + dashb.
  |
CMC API (or Mock)
```

---

## Quick Start

### Prerequisites

- Python 3.11+
- (Optional) [OpenRouter API key](https://openrouter.ai/keys) - for AI reasoning
- (Optional) [CoinMarketCap API key](https://pro.coinmarketcap.com/signup/) - for live market data

### Installation

```bash
# Clone the repo
git clone https://github.com/PremJibon/TWAK-Agent-BSC.git
cd TWAK-Agent-BSC

# Install dependencies
pip install -r requirements.txt

# Configure your environment
cp .env.example .env
# Edit .env with your API keys
```

### Run Modes

```bash
# Web Dashboard (recommended)
python app.py web
# Open http://localhost:8080

# Single CLI Cycle
python app.py cli --once

# Continuous Auto-Loop
python app.py cli --auto

# Use a Specific Strategy
python app.py cli --auto --strategy perp_rotation
```

---

## Available Strategies

| Strategy | ID | Description |
|----------|-----|-------------|
| **DCA + Sentiment** | `dca_sentiment` | DCA into BNB on dips using VWAP + Fear & Greed Index |
| **Perp Rotation** | `perp_rotation` | Rotate longs to USDT when funding rates signal overheating |
| **Copy-Trader** | `copy_trader` | Mirror top BSC whale wallets with risk filters |

---

## Configuration

Copy `.env.example` to `.env` and set your keys:

```env
OPENROUTER_API_KEY=sk-or-v1-...   # Required - AI reasoning brain
CMC_API_KEY=                       # Optional - live market data
OPENROUTER_MODEL=deepseek/deepseek-chat
INTERVAL_MIN=30
MAX_TRADE_USD=1000
MAX_EXPOSURE_PCT=60
DAILY_LOSS_PCT=5
SLIPPAGE_BPS=50
```

---

## Project Structure

```
TWAK-Agent-BSC/
  app.py              # Entry point (CLI + Web)
  config.py           # Environment config loader
  requirements.txt    # Python dependencies
  agent/
    core.py           # Decision loop, risk guardrails
    prompts.py        # System prompt + RAG templates
    strategies.py     # Strategy definitions
  data/
    models.py         # Pydantic data models
    cmc_client.py     # CMC API client + mock fallback
  web/
    server.py         # FastAPI server
    static/style.css  # Dashboard CSS (dark theme)
    templates/        # Jinja2 HTML templates
  logs/               # Decision history (JSONL)
```

---

## Web Dashboard

Start the dashboard and open [http://localhost:8080](http://localhost:8080):

- Portfolio stats (balance, invested %, positions)
- Manual cycle trigger + auto-loop toggle
- Strategy switcher
- Decision log table with risk check details
- Chain-of-thought reasoning viewer

---

## License

MIT

---

<div align="center">
Built with by Shahed Hossain Prem
</div>
