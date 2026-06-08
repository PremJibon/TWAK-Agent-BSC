"""TWAK-AGENT core: the autonomous decision loop with OpenRouter integration."""

import json
import time
import logging
import re as _re
from datetime import datetime, timezone
from typing import Optional
from pathlib import Path

import httpx

from .prompts import build_system_prompt, build_rag_context
from .strategies import get_strategy, list_strategies
from data.models import (
    MarketSnapshot, AgentDecision, TradeAction, RiskCheck, TwakPayload,
    Portfolio, Position
)
from data.cmc_client import CMCClient, MockCMCClient

logger = logging.getLogger("twak")


class TwakAgent:
    """Autonomous on-chain trading agent powered by OpenRouter LLM."""

    def __init__(self, config, strategy_id: str = "dca_sentiment"):
        self.config = config  # dict
        self.strategy = get_strategy(strategy_id) or get_strategy("dca_sentiment")
        self.log_dir = Path("logs")
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.decision_history: list[dict] = []
        self.trading_halted = False

        if config.get("cmc_api_key"):
            self.cmc = CMCClient(config["cmc_api_key"])
        else:
            self.cmc = MockCMCClient()
            logger.info("No CMC API key - using mock market data")

        self.openrouter_key = config.get("openrouter_api_key", "")
        self.openrouter_model = config.get("openrouter_model", "deepseek/deepseek-chat")

        self.portfolio = Portfolio(
            total_usd=10000.0,
            usdt_balance=10000.0,
            invested_pct=0.0,
            positions=[],
        )
        logger.info(f"TWAK-AGENT initialized with strategy: {self.strategy['name']}")

    def _fetch_market_snapshot(self) -> MarketSnapshot:
        fg = self.cmc.fetch_fear_greed()
        assets = self.cmc.fetch_quotes(["BTC", "ETH", "BNB"])
        funding = self.cmc.fetch_funding_rates()
        return MarketSnapshot(
            timestamp=datetime.now(timezone.utc).isoformat(),
            fear_greed=fg,
            assets=assets,
            funding_rates=funding,
            wallet_activity=[],
            portfolio=self.portfolio,
            recent_decisions=self.decision_history[-5:],
        )

    def _call_openrouter(self, system_prompt: str, rag_context: str) -> dict | None:
        if not self.openrouter_key:
            logger.warning("No OpenRouter API key configured - fallback decision")
            return self._fallback_decision()
        try:
            user_msg = (
                "Market data:\n\n" + rag_context +
                "\n\nAnalyze and output your decision as valid JSON matching the required schema."
            )
            with httpx.Client(timeout=60) as client:
                resp = client.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.openrouter_key}",
                        "Content-Type": "application/json",
                        "HTTP-Referer": "https://github.com/twak-agent",
                    },
                    json={
                        "model": self.openrouter_model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_msg},
                        ],
                        "temperature": 0.2,
                        "max_tokens": 1500,
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                content = data["choices"][0]["message"]["content"]
                json_start = content.find("{")
                json_end = content.rfind("}") + 1
                if json_start >= 0 and json_end > json_start:
                    return json.loads(content[json_start:json_end])
                logger.error(f"No JSON found in response: {content[:200]}")
                return self._fallback_decision()
        except Exception as e:
            logger.error(f"OpenRouter API call failed: {e}")
            return self._fallback_decision()

    def _fallback_decision(self) -> dict:
        fg = self.cmc.fetch_fear_greed()
        fg_val = fg.value if fg else 50
        decision = "HOLD"
        conf = 50
        if fg_val < 30 and self.portfolio.usdt_balance > 100:
            decision = "BUY"
            conf = 60
        elif fg_val > 80 and self.portfolio.invested_pct > 20:
            decision = "SELL"
            conf = 55
        return {
            "cycle_id": str(int(time.time())),
            "cot_reasoning": f"Fallback mode - F&G={fg_val}. Simple logic: buy on fear, sell on extreme greed.",
            "decision": decision,
            "confidence": conf,
            "trade": {
                "from_token": "USDT" if decision == "BUY" else ("BNB" if decision == "SELL" else ""),
                "to_token": "BNB" if decision == "BUY" else ("USDT" if decision == "SELL" else ""),
                "amount_usd": min(50, self.portfolio.usdt_balance) if decision == "BUY" else 0,
                "slippage_bps": 25,
                "urgency": "next_block",
            },
            "risk_check": {"status": "PASS", "size_ok": True, "exposure_ok": True, "drawdown_ok": True, "liquidity_ok": True},
        }

    def _apply_risk_guardrails(self, decision: dict) -> dict:
        config = self.config
        trade = decision.get("trade", {})
        amount = trade.get("amount_usd", 0)
        risk = decision.get("risk_check", {})

        size_ok = amount <= config.get("max_trade_usd", 1000)
        if not size_ok:
            trade["amount_usd"] = config.get("max_trade_usd", 1000)
            risk["size_ok"] = False

        exposure_ok = True
        if self.portfolio.total_usd > 0:
            new_exposure = (
                self.portfolio.invested_pct / 100 * self.portfolio.total_usd + amount
            ) / self.portfolio.total_usd * 100
            exposure_ok = new_exposure <= config.get("max_exposure_pct", 60)
            risk["exposure_ok"] = exposure_ok

        drawdown_ok = self.portfolio.daily_loss_pct < config.get("daily_loss_pct", 5)
        risk["drawdown_ok"] = drawdown_ok
        risk["liquidity_ok"] = True
        risk["status"] = "PASS" if all([size_ok, exposure_ok, drawdown_ok]) else "FAIL"
        decision["risk_check"] = risk

        if risk["status"] == "FAIL":
            trade["amount_usd"] = 0
            decision["decision"] = "HOLD"
            logger.warning(f"Risk check FAILED: {risk}")

        return decision

    def run_cycle(self) -> AgentDecision:
        if self.trading_halted:
            logger.warning("Trading halted due to daily loss limit")
            return AgentDecision(
                cycle_id=str(int(time.time())),
                cot_reasoning="Trading halted - daily loss limit exceeded",
                decision="HOLD",
                confidence=0,
                next_review=datetime.now(timezone.utc).isoformat(),
            )

        market = self._fetch_market_snapshot()
        fg_val = market.fear_greed.value if market.fear_greed else "N/A"
        btc_price = market.assets.get("BTC")
        btc_str = f"${btc_price.price_usd:.0f}" if btc_price else "N/A"
        logger.info(f"Market: F&G={fg_val}, BTC={btc_str}")

        sys_prompt = build_system_prompt(self.strategy, self.config)
        rag = build_rag_context(market, self.strategy, self.config)

        raw_decision = self._call_openrouter(sys_prompt, rag)
        raw_decision = self._apply_risk_guardrails(raw_decision)

        trade_data = raw_decision.get("trade", {})
        trade_action = TradeAction(
            from_token=trade_data.get("from_token", ""),
            to_token=trade_data.get("to_token", ""),
            amount_usd=trade_data.get("amount_usd", 0),
            slippage_bps=trade_data.get("slippage_bps", 25),
            urgency=trade_data.get("urgency", "next_block"),
        ) if trade_data.get("from_token") else None

        risk_data = raw_decision.get("risk_check", {})
        risk_check = RiskCheck(
            status=risk_data.get("status", "SKIP"),
            size_ok=risk_data.get("size_ok", True),
            exposure_ok=risk_data.get("exposure_ok", True),
            drawdown_ok=risk_data.get("drawdown_ok", True),
            liquidity_ok=risk_data.get("liquidity_ok", True),
        )

        twak_data = raw_decision.get("twak_payload", {})
        twak_payload = TwakPayload(
            method=twak_data.get("method", "swap"),
            params=twak_data.get("params", {}),
        ) if twak_data else None

        decision = AgentDecision(
            cycle_id=raw_decision.get("cycle_id", str(int(time.time()))),
            cot_reasoning=raw_decision.get("cot_reasoning", ""),
            decision=raw_decision.get("decision", "HOLD"),
            confidence=raw_decision.get("confidence", 50),
            trade=trade_action,
            risk_check=risk_check,
            twak_payload=twak_payload,
            next_review=datetime.now(timezone.utc).isoformat(),
            personality_note=raw_decision.get("personality_note", ""),
        )

        self.decision_history.append(decision.to_dict())
        self._log_decision(decision)

        if decision.decision in ("BUY", "SELL", "ROTATE") and decision.trade and decision.trade.amount_usd > 0:
            self._update_portfolio(decision)

        return decision

    def _update_portfolio(self, decision: AgentDecision):
        trade = decision.trade
        if trade.from_token == "USDT" and trade.to_token:
            self.portfolio.usdt_balance -= trade.amount_usd
            self.portfolio.invested_pct = (1 - self.portfolio.usdt_balance / self.portfolio.total_usd) * 100
            self.portfolio.positions.append(Position(
                token=trade.to_token, type="spot", notional_usd=trade.amount_usd,
            ))
        elif trade.to_token == "USDT" and trade.from_token:
            self.portfolio.usdt_balance += trade.amount_usd
            self.portfolio.invested_pct = (1 - self.portfolio.usdt_balance / self.portfolio.total_usd) * 100
            self.portfolio.positions = [p for p in self.portfolio.positions if p.token != trade.from_token]

    def _log_decision(self, decision: AgentDecision):
        log_file = self.log_dir / f"decisions_{datetime.now().strftime('%Y%m%d')}.jsonl"
        log_line = json.dumps(decision.to_dict()) + "\n"
        with open(log_file, "a") as f:
            f.write(log_line)

    def switch_strategy(self, strategy_id: str) -> bool:
        new_strategy = get_strategy(strategy_id)
        if new_strategy:
            self.strategy = new_strategy
            logger.info(f"Switched to strategy: {new_strategy['name']}")
            return True
        return False

    def close(self):
        self.cmc.close()
