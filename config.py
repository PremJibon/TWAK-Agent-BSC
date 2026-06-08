"""TWAK-AGENT Configuration Manager.
Loads all settings from .env and provides typed access.
"""

import os
import json
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent

@dataclass
class Config:
    """All TWAK-AGENT configuration."""
    # OpenRouter
    openrouter_api_key: str
    openrouter_model: str = "deepseek/deepseek-chat"

    # CoinMarketCap (optional)
    cmc_api_key: Optional[str] = None

    # Decision Loop
    interval_min: int = 30

    # Risk Guardrails
    max_trade_usd: float = 1000.0
    max_exposure_pct: float = 60.0
    daily_loss_pct: float = 5.0
    slippage_bps: int = 50
    min_volume_usd: float = 5_000_000
    blacklist: list[str] = field(default_factory=list)
    whitelist: list[str] = field(default_factory=list)

    # Wallet tracking
    watch_window_h: int = 4

    @classmethod
    def load(cls, env_path: Optional[str] = None) -> "Config":
        load_dotenv(env_path or BASE_DIR / ".env")

        def parse_list(val: Optional[str]) -> list[str]:
            if not val or val == "[]":
                return []
            try:
                return json.loads(val)
            except json.JSONDecodeError:
                return [x.strip() for x in val.strip("[]").split(",") if x.strip()]

        return cls(
            openrouter_api_key=os.getenv("OPENROUTER_API_KEY", ""),
            openrouter_model=os.getenv("OPENROUTER_MODEL", "deepseek/deepseek-chat"),
            cmc_api_key=os.getenv("CMC_API_KEY", "") or None,
            interval_min=int(os.getenv("INTERVAL_MIN", "30")),
            max_trade_usd=float(os.getenv("MAX_TRADE_USD", "1000")),
            max_exposure_pct=float(os.getenv("MAX_EXPOSURE_PCT", "60")),
            daily_loss_pct=float(os.getenv("DAILY_LOSS_PCT", "5")),
            slippage_bps=int(os.getenv("SLIPPAGE_BPS", "50")),
            min_volume_usd=float(os.getenv("MIN_VOLUME_USD", "5000000")),
            blacklist=parse_list(os.getenv("BLACKLIST")),
            whitelist=parse_list(os.getenv("WHITELIST")),
            watch_window_h=int(os.getenv("WATCH_WINDOW_H", "4")),
        )

    def to_dict(self) -> dict:
        return {
            "openrouter_model": self.openrouter_model,
            "has_cmc_key": bool(self.cmc_api_key),
            "interval_min": self.interval_min,
            "max_trade_usd": self.max_trade_usd,
            "max_exposure_pct": self.max_exposure_pct,
            "daily_loss_pct": self.daily_loss_pct,
            "slippage_bps": self.slippage_bps,
            "min_volume_usd": self.min_volume_usd,
            "blacklist": self.blacklist,
            "whitelist": self.whitelist,
            "watch_window_h": self.watch_window_h,
        }
