"""Built-in trading strategy templates.
All three strategies from the TWAK-AGENT reference.
"""

PERP_ROTATION = {
    "id": "perp_rotation",
    "name": "FundingRotator_v1",
    "type": "perp_rotation",
    "description": (
        "Perp rotation: when F&G > 75 AND any perp funding (8h) > 0.020%, "
        "reduce long exposure by 50% and park proceeds in USDT. "
        "Re-enter when F&G < 45 OR funding drops below 0.010%."
    ),
    "entry": "F&G < 45 OR perp funding (8h) < 0.010%",
    "exit": "F&G > 75 AND any perp funding (8h) > 0.020%",
    "tags": ["perp", "rotation", "funding", "fear-greed"],
}

DCA_SENTIMENT = {
    "id": "dca_sentiment",
    "name": "DCAAccumulator_v1",
    "type": "dca",
    "description": (
        "DCA into BNB on dips. Every 4h, buy $50 of BNB if price is below its "
        "20-period VWAP. Skip cycle if F&G > 70 (market too hot)."
    ),
    "entry": "BNB price below 20-period VWAP AND F&G <= 70",
    "exit": "Stop-loss at -15% from avg cost OR take-profit at +30%",
    "tags": ["dca", "bnb", "vwap", "accumulation"],
}

COPY_TRADER = {
    "id": "copy_trader",
    "name": "WhaleMirror_v1",
    "type": "copy_trade",
    "description": (
        "Mirror top-5 BSC whale wallets ranked by 30-day PnL. Copy buys/sells "
        "over $10k notional with overrides: scale to 5% of portfolio, "
        "skip tokens with market cap < $5M, 2-min delay, skip if >80% invested."
    ),
    "entry": "Whale wallet (top-5 by 30d PnL) executes BUY/SELL > $10k",
    "exit": "Whale closes position OR -10% trailing stop from copy entry",
    "tags": ["copy-trade", "whale", "bsc", "risk-filtered"],
}

STRATEGY_REGISTRY = {
    "perp_rotation": PERP_ROTATION,
    "dca_sentiment": DCA_SENTIMENT,
    "copy_trader": COPY_TRADER,
}


def get_strategy(strategy_id: str) -> dict | None:
    return STRATEGY_REGISTRY.get(strategy_id)


def list_strategies() -> list[dict]:
    return [
        {"id": s["id"], "name": s["name"], "type": s["type"], "tags": s["tags"],
         "description": s["description"][:80] + "..."}
        for s in STRATEGY_REGISTRY.values()
    ]
