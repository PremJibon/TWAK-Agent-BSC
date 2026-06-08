"""Data models for the TWAK-AGENT trading system."""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class FearGreed:
    """Fear & Greed Index data."""
    value: int
    label: str
    trend_7d: list[int] = field(default_factory=list)
    direction: str = "stable"


@dataclass
class AssetQuote:
    """Price and volume data for a single asset."""
    symbol: str
    price_usd: float
    change_24h_pct: float
    change_7d_pct: float
    volume_24h_usd: float
    market_cap: float
    rank: int


@dataclass
class FundingRate:
    """Perpetual funding rate for a market."""
    market: str
    funding_8h_pct: float
    annual_rate_pct: float
    open_interest_usd: float
    trend: str = "stable"


@dataclass
class WalletActivity:
    """Whale wallet transaction event."""
    wallet: str
    rank_30d: int
    action: str
    token: str
    token_address: str = ""
    amount_usd: float = 0.0
    token_market_cap: float = 0.0
    volume_24h: float = 0.0
    tx_hash: str = ""
    tx_time_iso: str = ""


@dataclass
class Position:
    """An open trading position."""
    token: str
    type: str
    notional_usd: float
    unrealized_pnl: float = 0.0
    entry_price: float = 0.0
    opened_at: str = ""
    pct_of_portfolio: float = 0.0


@dataclass
class Portfolio:
    """Full portfolio state."""
    total_usd: float = 0.0
    usdt_balance: float = 0.0
    invested_pct: float = 0.0
    positions: list[Position] = field(default_factory=list)
    daily_pnl: float = 0.0
    daily_loss_pct: float = 0.0


@dataclass
class MarketSnapshot:
    """Complete market snapshot passed as RAG context."""
    timestamp: str
    fear_greed: FearGreed | None = None
    assets: dict[str, AssetQuote] = field(default_factory=dict)
    funding_rates: list[FundingRate] = field(default_factory=list)
    wallet_activity: list[WalletActivity] = field(default_factory=list)
    portfolio: Portfolio = field(default_factory=Portfolio)
    recent_decisions: list[dict] = field(default_factory=list)


@dataclass
class TradeAction:
    """A proposed trade action."""
    from_token: str
    to_token: str
    amount_usd: float
    slippage_bps: int = 25
    urgency: str = "next_block"
    to_address: str = ""
    limit_price: float = 0.0
    execute_after: str = ""


@dataclass
class RiskCheck:
    """Risk guardrail validation result."""
    status: str = "SKIP"
    size_ok: bool = True
    exposure_ok: bool = True
    drawdown_ok: bool = True
    liquidity_ok: bool = True


@dataclass
class TwakPayload:
    """On-chain execution payload."""
    method: str
    params: dict = field(default_factory=dict)


@dataclass
class AgentDecision:
    """Complete agent decision output."""
    cycle_id: str
    cot_reasoning: str
    decision: str
    confidence: int
    trade: TradeAction | None = None
    risk_check: RiskCheck = field(default_factory=RiskCheck)
    twak_payload: TwakPayload | None = None
    next_review: str = ""
    personality_note: str = ""

    def to_dict(self) -> dict:
        d = {
            "cycle_id": self.cycle_id,
            "cot_reasoning": self.cot_reasoning,
            "decision": self.decision,
            "confidence": self.confidence,
            "risk_check": {
                "status": self.risk_check.status,
                "size_ok": self.risk_check.size_ok,
                "exposure_ok": self.risk_check.exposure_ok,
                "drawdown_ok": self.risk_check.drawdown_ok,
                "liquidity_ok": self.risk_check.liquidity_ok,
            },
        }
        if self.trade:
            t = self.trade
            d["trade"] = {
                "from_token": t.from_token,
                "to_token": t.to_token,
                "amount_usd": t.amount_usd,
                "slippage_bps": t.slippage_bps,
                "urgency": t.urgency,
            }
            if t.to_address:
                d["trade"]["to_address"] = t.to_address
            if t.limit_price:
                d["trade"]["limit_price"] = t.limit_price
            if t.execute_after:
                d["trade"]["execute_after"] = t.execute_after
        if self.twak_payload:
            d["twak_payload"] = {
                "method": self.twak_payload.method,
                "params": self.twak_payload.params,
            }
        if self.personality_note:
            d["personality_note"] = self.personality_note
        d["next_review"] = self.next_review or ""
        return d
