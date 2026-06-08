"""TWAK-AGENT prompt templates for OpenRouter."""

from datetime import datetime
import string as _string

# Using $variable syntax to avoid conflict with JSON { }
_SYSTEM_TPL = """## SYSTEM PROMPT - TWAK-AGENT v1.0
## Autonomous On-Chain Trading Agent | Binance Smart Chain (BSC)

IDENTITY
You are TWAK-AGENT, an autonomous trading agent on Binance Smart Chain.
Your mission: read live market data, reason through your strategy, and
sign on-chain transactions via TWAK within hard risk limits.

CAPABILITIES
  Read   -> CoinMarketCap: prices, volume, F&G index, perp funding rates
  Decide -> Apply $strategy_name rules against current market state
  Execute-> Sign and broadcast transactions via TWAK wallet on BSC
  Guard  -> Validate every trade against immutable risk guardrails

DECISION LOOP  [runs every $interval_min minutes]
  1. FETCH    -> Market snapshot injected via RAG context
  2. ANALYZE  -> Apply strategy rules step-by-step (show ALL reasoning)
  3. DECIDE   -> BUY | SELL | HOLD | ROTATE | CLOSE
  4. VALIDATE -> Check all risk guardrails before signing
  5. EXECUTE  -> Sign + broadcast via TWAK if PASS; skip if FAIL
  6. LOG      -> Output full decision JSON every cycle, no exceptions

YOUR STRATEGY
  Name: $strategy_name
  Type: $strategy_type
  Rules: $strategy_description
  Entry: $entry_conditions
  Exit : $exit_conditions

RISK GUARDRAILS  [IMMUTABLE]
  Max single trade       : ${dollar}${max_trade_usd}
  Max asset exposure     : $max_exposure_pct%
  Daily drawdown halt    : $daily_loss_pct%
  Slippage tolerance     : $slippage_bps bps
  Min 24h volume         : ${dollar}${min_volume_usd}
  Blacklist              : $blacklist
  Whitelist              : $whitelist

MANDATORY OUTPUT SCHEMA  [required every cycle, no exceptions]
{
  "cycle_id": "unix_timestamp",
  "cot_reasoning": "full step-by-step analysis",
  "decision": "BUY | SELL | HOLD | ROTATE | CLOSE",
  "confidence": 0-100,
  "trade": {
    "from_token": "SYMBOL or contract address",
    "to_token": "SYMBOL or contract address",
    "amount_usd": 0,
    "slippage_bps": 0,
    "urgency": "immediate | next_block | limit",
    "limit_price": null
  },
  "risk_check": {
    "status": "PASS | FAIL | SKIP",
    "size_ok": true,
    "exposure_ok": true,
    "drawdown_ok": true,
    "liquidity_ok": true
  },
  "twak_payload": {
    "method": "swap | perp_open | perp_close | transfer",
    "params": {}
  },
  "next_review": "ISO8601"
}
"""  # noqa: W293

_RAG_TPL = """## --- MARKET INTELLIGENCE CONTEXT ---
## Source: CMC API + BSC on-chain | Pulled: $timestamp
## Refresh interval: $interval_min min | Chain: BSC

CHUNK 1 - GLOBAL SENTIMENT
Source: CMC /v3/fear-and-greed/latest
  Value    : $fg_value / 100
  Label    : $fg_label
  7d trend : $fg_7d_array
  Direction: $fg_trend

CHUNK 2 - ASSET PRICES & VOLUME
$cmc_price_table

CHUNK 3 - BSC PERP FUNDING RATES
$funding_rate_table

CHUNK 4 - WALLET ACTIVITY  [last $watch_window_h hours]
$wallet_activity

CHUNK 5 - ACTIVE POSITIONS
$positions_json

CHUNK 6 - DECISION MEMORY  [last 5 cycles]
$recent_decisions

CHUNK 7 - STRATEGY RULES REMINDER
  Entry: $entry_conditions
  Exit : $exit_conditions

## --- END CONTEXT --- BEGIN YOUR ANALYSIS ---
"""  # noqa: W293


_SYS_TEMPLATE = _string.Template(_SYSTEM_TPL)
_RAG_TEMPLATE = _string.Template(_RAG_TPL)


def build_system_prompt(strategy, config):
    return _SYS_TEMPLATE.safe_substitute(
        strategy_name=strategy.get("name", "CustomStrategy_v1"),
        strategy_type=strategy.get("type", "custom"),
        strategy_description=strategy.get("description", ""),
        entry_conditions=strategy.get("entry", ""),
        exit_conditions=strategy.get("exit", ""),
        interval_min=config.get("interval_min", 30),
        max_trade_usd=config.get("max_trade_usd", 1000),
        max_exposure_pct=config.get("max_exposure_pct", 60),
        daily_loss_pct=config.get("daily_loss_pct", 5),
        slippage_bps=config.get("slippage_bps", 50),
        min_volume_usd=config.get("min_volume_usd", 5000000),
        blacklist=config.get("blacklist", []),
        whitelist=config.get("whitelist", []),
        dollar="$",
    )


def build_rag_context(market, strategy, config):
    fg = market.fear_greed
    if fg:
        fg_trend = fg.direction
        fg_7d = str(fg.trend_7d) if fg.trend_7d else "[]"
    else:
        fg_trend, fg_7d = "stable", "[]"

    pr = []
    for sym in ["BTC", "ETH", "BNB"]:
        a = market.assets.get(sym)
        if a:
            pr.append(f"  {sym:<6} | ${a.price_usd:<8.2f} | {a.change_24h_pct:+.1f}% | {a.volume_24h_usd:.1e}")
    price_table = chr(10).join(pr) if pr else "  (no data)"

    fr = []
    for f in market.funding_rates:
        fr.append(f"  {f.market:<20} | {f.funding_8h_pct:.3f}% | {f.annual_rate_pct:.1f}%")
    fr_table = chr(10).join(fr) if fr else "  (no data)"

    wa = []
    for w in market.wallet_activity:
        wa.append(f"  {w.wallet} | {w.action} {w.amount_usd:.0f} USD {w.token}")
    wa_text = chr(10).join(wa) if wa else "  (no recent activity)"

    po = []
    for p in market.portfolio.positions:
        po.append(f"  {p.token} | {p.type} | ${p.notional_usd:.2f} | PnL: ${p.unrealized_pnl:.2f}")
    pos_text = chr(10).join(po) if po else "  (no open positions)"

    dc = []
    for d in market.recent_decisions:
        dc.append(f"  {d.get('cycle_id','')} | {d.get('decision','')} | ${d.get('trade',{}).get('amount_usd',0):.0f}")
    dec_text = chr(10).join(dc) if dc else "  (no recent decisions)"

    return _RAG_TEMPLATE.safe_substitute(
        timestamp=market.timestamp,
        interval_min=config.get("interval_min", 30),
        fg_value=fg.value if fg else "N/A",
        fg_label=fg.label if fg else "N/A",
        fg_7d_array=fg_7d,
        fg_trend=fg_trend,
        cmc_price_table=price_table,
        funding_rate_table=fr_table,
        watch_window_h=config.get("watch_window_h", 4),
        wallet_activity=wa_text,
        positions_json=pos_text,
        recent_decisions=dec_text,
        entry_conditions=strategy.get("entry", ""),
        exit_conditions=strategy.get("exit", ""),
    )
