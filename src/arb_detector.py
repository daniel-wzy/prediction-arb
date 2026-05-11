"""
Detect arbitrage opportunities between matched markets
"""
from dataclasses import dataclass
from typing import List, Tuple, Optional
from datetime import datetime

# Platform trading fees (approximate)
KALSHI_FEE = 0.01   # ~1% per side
POLY_FEE   = 0.02   # ~2% per side
TOTAL_FEES = KALSHI_FEE + POLY_FEE

@dataclass
class ArbOpportunity:
    kalshi_market: dict
    poly_market: dict
    similarity: float

    # Pricing
    kalshi_yes: float
    kalshi_no: float
    poly_yes: float
    poly_no: float

    # The arb
    buy_yes_on: str    # "kalshi" or "polymarket"
    buy_no_on: str
    yes_price: float   # what you pay for YES
    no_price: float    # what you pay for NO
    gross_spread: float  # sum of YES + NO prices (< 1.0 = arb exists)
    net_spread: float    # after fees
    profit_pct: float    # net profit as % of capital deployed

    detected_at: str

    @property
    def is_profitable(self) -> bool:
        return self.net_spread > 0

    @property
    def summary(self) -> str:
        return (
            f"{'✅' if self.is_profitable else '⚠️'} ARB: {self.kalshi_market['title'][:60]}\n"
            f"  Buy YES on {self.buy_yes_on.upper()} @ {self.yes_price:.1%}\n"
            f"  Buy NO  on {self.buy_no_on.upper()} @ {self.no_price:.1%}\n"
            f"  Gross spread: {1 - self.gross_spread:.2%} | Net (after fees): {self.net_spread:.2%}\n"
            f"  Profit on $100: ${100 * self.net_spread:.2f}\n"
            f"  Similarity match: {self.similarity:.0%}"
        )


def detect_arb(
    kalshi_market: dict,
    poly_market: dict,
    similarity: float,
    min_net_spread: float = 0.03
) -> Optional[ArbOpportunity]:
    """
    Check if two matched markets have an arb opportunity.

    Strategy: Buy YES on cheaper platform, NO on cheaper platform
    If YES_price + NO_price < 1.0, there's gross arb.
    After fees, if still < 1.0, it's profitable.
    """
    k_yes = kalshi_market.get("yes_price", 0)
    k_no = kalshi_market.get("no_price", 0)
    p_yes = poly_market.get("yes_price", 0)
    p_no = poly_market.get("no_price", 0)

    if not all([k_yes, k_no, p_yes, p_no]):
        return None

    # Find cheapest YES and NO across platforms
    if k_yes <= p_yes:
        buy_yes_on = "kalshi"
        yes_price = k_yes
    else:
        buy_yes_on = "polymarket"
        yes_price = p_yes

    if k_no <= p_no:
        buy_no_on = "kalshi"
        no_price = k_no
    else:
        buy_no_on = "polymarket"
        no_price = p_no

    gross_spread = yes_price + no_price
    net_spread = (1.0 - gross_spread) - TOTAL_FEES
    profit_pct = net_spread / gross_spread if gross_spread > 0 else 0

    # Only return if there's meaningful gross arb (even if fees eat it)
    # We show near-arb too so user can monitor
    if gross_spread >= 1.05:  # No arb, prices sum to more than $1
        return None

    return ArbOpportunity(
        kalshi_market=kalshi_market,
        poly_market=poly_market,
        similarity=similarity,
        kalshi_yes=k_yes,
        kalshi_no=k_no,
        poly_yes=p_yes,
        poly_no=p_no,
        buy_yes_on=buy_yes_on,
        buy_no_on=buy_no_on,
        yes_price=yes_price,
        no_price=no_price,
        gross_spread=gross_spread,
        net_spread=net_spread,
        profit_pct=profit_pct,
        detected_at=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    )


def scan_for_arb(
    matched_pairs: List[Tuple[dict, dict, float]],
    min_net_spread: float = 0.03
) -> List[ArbOpportunity]:
    """Scan all matched pairs for arb opportunities"""
    opportunities = []

    for k_market, p_market, similarity in matched_pairs:
        opp = detect_arb(k_market, p_market, similarity, min_net_spread)
        if opp:
            opportunities.append(opp)

    # Sort by net spread (best first)
    opportunities.sort(key=lambda x: x.net_spread, reverse=True)
    return opportunities
