"""
Kalshi API client - fetches live market prices
Docs: https://trading-api.readme.io/reference/getmarkets
"""
import requests
from typing import List, Optional

BASE_URL = "https://api.elections.kalshi.com/trade-api/v2"

class KalshiClient:
    def __init__(self, api_key: Optional[str] = None):
        self.session = requests.Session()
        self.session.headers.update({
            "accept": "application/json",
            "content-type": "application/json"
        })
        if api_key:
            self.session.headers["Authorization"] = f"Bearer {api_key}"

    def get_markets(self, limit: int = 200, status: str = "open") -> List[dict]:
        try:
            resp = self.session.get(
                f"{BASE_URL}/markets",
                params={"limit": limit, "status": status},
                timeout=10
            )
            resp.raise_for_status()
            return resp.json().get("markets", [])
        except Exception as e:
            print(f"[Kalshi] Error: {e}")
            return []

    def parse_market(self, market: dict) -> Optional[dict]:
        try:
            # API returns dollar values directly (e.g. 0.42 = 42 cents)
            yes_bid = float(market.get("yes_bid_dollars") or 0)
            yes_ask = float(market.get("yes_ask_dollars") or 0)
            no_bid = float(market.get("no_bid_dollars") or 0)
            no_ask = float(market.get("no_ask_dollars") or 0)

            # Use midpoint
            yes_price = (yes_bid + yes_ask) / 2 if (yes_bid + yes_ask) > 0 else None
            no_price = (no_bid + no_ask) / 2 if (no_bid + no_ask) > 0 else None

            if yes_price is None or yes_price == 0:
                return None

            if no_price is None or no_price == 0:
                no_price = 1.0 - yes_price

            title = market.get("title", "") or market.get("yes_sub_title", "")
            if not title:
                return None

            return {
                "platform": "kalshi",
                "id": market.get("ticker"),
                "title": title,
                "yes_price": round(yes_price, 4),
                "no_price": round(no_price, 4),
                "yes_bid": yes_bid,
                "yes_ask": yes_ask,
                "volume": float(market.get("volume_fp") or market.get("volume_24h_fp") or 0),
                "close_time": market.get("close_time"),
                "category": market.get("event_ticker", ""),
                "raw": market
            }
        except Exception as e:
            return None
