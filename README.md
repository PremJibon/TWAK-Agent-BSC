# TWAK-AGENT v1.0

Autonomous On-Chain Trading Agent for Binance Smart Chain (BSC).

## Overview

TWAK-AGENT is an AI-powered trading agent that reads live market data from CoinMarketCap, reasons through configurable strategies using an LLM (via OpenRouter), and outputs structured trading decisions with risk guardrails.

Built from the [TWAK-AGENT prompt engineering reference](https://github.com/twak-agent/prompts).

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Start the web dashboard
python app.py web

# Or run a single CLI decision cycle
python app.py cli --once

# Run continuous loop
python app.py cli --auto
```

## Available Strategies

| Strategy | ID | Description |
|----------|-----|-------------|
| DCA + Sentiment | `dca_sentiment` | DCA into BNB on dips using VWAP + Fear & Greed |
| Perp Rotation | `perp_rotation` | Rotate longs to USDT when market is overheated |
| Copy-Trader | `copy_trader` | Mirror top BSC whale wallets with risk filters |

## Configuration

Edit `.env` in the project root:

```
OPENROUTER_API_KEY=sk-or-...           # Required - powers the AI brain
OPENROUTER_MODEL=deepseek/deepseek-chat # Any OpenRouter model
CMC_API_KEY=                            # Optional - for live data
INTERVAL_MIN=30                         # Decision cycle interval
MAX_TRADE_USD=1000                      # Max trade size
MAX_EXPOSURE_PCT=60                     # Max per-asset exposure
DAILY_LOSS_PCT=5                        # Daily drawdown limit
SLIPPAGE_BPS=50                         # Max slippage
```

## Architecture

```
app.py              # Entry point (CLI + Web)
agent/
  core.py           # TWAK agent decision loop
  prompts.py        # System prompt + RAG templates
  strategies.py     # Strategy definitions (3 presets)
data/
  models.py         # Data models
  cmc_client.py     # CoinMarketCap API + mock client
web/
  server.py         # FastAPI web server
  templates/        # HTML dashboard templates
  static/           # CSS styles
logs/               # Decision history (JSONL)
```

## Decision Loop

1. **FETCH** - Market snapshot via CMC API (or mock)
2. **ANALYZE** - Build system prompt + RAG context
3. **DECIDE** - LLM generates BUY/SELL/HOLD decision
4. **VALIDATE** - Risk guardrails applied
5. **EXECUTE** - Decision logged (on-chain exec via TWAK wallet TBD)
6. **LOG** - JSON output to file + dashboard

## Web Dashboard

Start the dashboard and open http://localhost:8080:

- View portfolio stats
- Run decision cycles manually or auto
- Switch strategies on the fly
- Browse decision history
- See chain-of-thought reasoning

## OpenRouter

The agent uses OpenRouter to access LLMs. Your API key is in `.env`.

Supported models (set `OPENROUTER_MODEL`):
- `deepseek/deepseek-chat` (default)
- `anthropic/claude-3.5-sonnet`
- `openai/gpt-4o`
- `google/gemini-2.0-flash-001`
- Any model on [OpenRouter](https://openrouter.ai/models)

## License

MIT
