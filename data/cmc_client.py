"""CoinMarketCap API client for live market data."""

import httpx
from datetime import datetime
from typing import Optional

from .models import (
    FearGreed, AssetQuote, FundingRate, WalletActivity,
    MarketSnapshot, Portfolio, Position
)


class CMCClient:
    """Client for CoinMarketCap Pro API."""
    BASE_URL = "https://pro-api.coinmarketcap.com"
    SANDBOX_URL = "https://sandbox-api.coinmarketcap.com"

    def __init__(self, api_key: str, sandbox: bool = False):
        self.api_key = api_key
        self.base = self.SANDBOX_URL if sandbox else self.BASE_URL
        self.client = httpx.Client(
            base_url=self.base,
            headers={"X-CMC_PRO_API_KEY": api_key, "Accept": "application/json"}
        )

    def fetch_fear_greed(self) -> Optional[FearGreed]:
        try:
            r = self.client.get("/v3/fear-and-greed/latest")
            r.raise_for_status()
            data = r.json()["data"]
            return FearGreed(
                value=int(data.get("value", 50)),
                label=data.get("value_classification", "Neutral"),
                trend_7d=[int(x.get("value", 50)) for x in data.get("history", [])][:7],
            )
        except Exception as e:
            print(f"[CMC] Fear & Greed fetch failed: {e}")
            return None

    def fetch_quotes(self, symbols: list[str]) -> dict[str, AssetQuote]:
        result = {}
        try:
            r = self.client.get(
                "/v2/cryptocurrency/quotes/latest",
                params={"symbol": ",".join(symbols)}
            )
            r.raise_for_status()
            raw = r.json()["data"]
            for sym, items in raw.items():
                if not items:
                    continue
                q = items[0]["quote"]["USD"]
                result[sym] = AssetQuote(
                    symbol=sym,
                    price_usd=q["price"],
                    change_24h_pct=q.get("percent_change_24h", 0),
                    change_7d_pct=q.get("percent_change_7d", 0),
                    volume_24h_usd=q.get("volume_24h", 0),
                    market_cap=q.get("market_cap", 0),
                    rank=items[0].get("cmc_rank", 0),
                )
        except Exception as e:
            print(f"[CMC] Quotes fetch failed: {e}")
        return result

    def fetch_funding_rates(self) -> list[FundingRate]:
        try:
            r = self.client.get("/v3/derivatives/funding-rates")
            r.raise_for_status()
            raw = r.json()["data"]
            rates = []
            for item in raw[:10]:
                rates.append(FundingRate(
                    market=item.get("market", ""),
                    funding_8h_pct=float(item.get("funding_rate_8h", 0)),
                    annual_rate_pct=float(item.get("annual_rate", 0)),
                    open_interest_usd=float(item.get("open_interest_usd", 0)),
                    trend=item.get("trend", "stable"),
                ))
            return rates
        except Exception as e:
            print(f"[CMC] Funding rates fetch failed: {e}")
            return []

    def close(self):
        self.client.close()


class MockCMCClient:
    """Mock client that returns sample data when no CMC API key is configured."""

    def fetch_fear_greed(self) -> FearGreed:
        return FearGreed(value=58, label="Greed", trend_7d=[72, 68, 75, 80, 82, 79, 82])

    def fetch_quotes(self, symbols: list[str] = ["BTC", "ETH", "BNB"]) -> dict[str, AssetQuote]:
        return {
            "BTC": AssetQuote(symbol="BTC", price_usd=97400, change_24h_pct=4.2, change_7d_pct=12.1, volume_24h_usd=48.2e9, market_cap=1.92e12, rank=1),
            "ETH": AssetQuote(symbol="ETH", price_usd=3540, change_24h_pct=5.8, change_7d_pct=9.4, volume_24h_usd=21.1e9, market_cap=426e9, rank=2),
            "BNB": AssetQuote(symbol="BNB", price_usd=712, change_24h_pct=2.1, change_7d_pct=6.8, volume_24h_usd=2.4e9, market_cap=104e9, rank=4),
        }

    def fetch_funding_rates(self) -> list[FundingRate]:
        return [
            FundingRate(market="BTC-PERP-BSC", funding_8h_pct=0.022, annual_rate_pct=10.0, open_interest_usd=2.1e9, trend="rising"),
            FundingRate(market="ETH-PERP-BSC", funding_8h_pct=0.031, annual_rate_pct=14.1, open_interest_usd=890e6, trend="rising"),
            FundingRate(market="BNB-PERP-BSC", funding_8h_pct=0.015, annual_rate_pct=6.8, open_interest_usd=340e6, trend="stable"),
        ]

    def close(self):
        pass
