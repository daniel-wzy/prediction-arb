"""
Polymarket API client - fetches live market prices
Docs: https://docs.polymarket.com
"""
import requests
from typing import List, Optional

GAMMA_URL = "https://gamma-api.polymarket.com"
CLOB_URL = "https://clob.polymarket.com"

class PolymarketClient:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({"accept": "application/json"})

    def get_markets(self, limit: int = 100, active: bool = True) -> List[dict]:
        """Fetch active markets from Gamma API"""
        try:
            resp = self.session.get(
                f"{GAMMA_URL}/markets",
                params={"limit": limit, "active": str(active).lower(), "closed": "false"},
                timeout=10
            )
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            print(f"[Polymarket] Error fetching markets: {e}")
            return []

    def get_market_prices(self, condition_id: str) -> Optional[dict]:
        """Get live orderbook prices from CLOB"""
        try:
            resp = self.session.get(
                f"{CLOB_URL}/midpoint",
                params={"token_id": condition_id},
                timeout=10
            )
            if resp.status_code == 200:
                return resp.json()
        except Exception as e:
            pass
        return None

    def parse_market(self, market: dict) -> Optional[dict]:
        """Normalize Polymarket market to standard format"""
        try:
            outcomes = market.get("outcomes", "[]")
            if isinstance(outcomes, str):
                import json
                outcomes = json.loads(outcomes)

            outcome_prices = market.get("outcomePrices", "[]")
            if isinstance(outcome_prices, str):
                import json
                outcome_prices = json.loads(outcome_prices)

            if not outcomes or not outcome_prices:
                return None

            # YES is typically index 0
            yes_price = float(outcome_prices[0]) if outcome_prices else None
            no_price = float(outcome_prices[1]) if len(outcome_prices) > 1 else None

            if yes_price is None:
                return None

            if no_price is None:
                no_price = 1.0 - yes_price

            return {
                "platform": "polymarket",
                "id": market.get("conditionId") or market.get("id"),
                "slug": market.get("slug", ""),
                "title": market.get("question", market.get("title", "")),
                "yes_price": round(yes_price, 4),
                "no_price": round(no_price, 4),
                "volume": float(market.get("volume", 0) or 0),
                "close_time": market.get("endDate"),
                "category": market.get("category", ""),
                "raw": market
            }
        except Exception as e:
            return None
