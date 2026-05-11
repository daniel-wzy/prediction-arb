"""
Send arb alerts to Discord
"""
import os
import requests
from typing import List
from src.arb_detector import ArbOpportunity

def send_discord_alert(opportunities: List[ArbOpportunity], webhook_url: str):
    """Post arb opportunities to Discord"""
    if not opportunities or not webhook_url:
        return

    profitable = [o for o in opportunities if o.is_profitable]
    near_arb = [o for o in opportunities if not o.is_profitable and o.gross_spread < 1.0]

    lines = ["# 🔀 Prediction Market Arb Scanner\n"]

    if profitable:
        lines.append(f"## ✅ {len(profitable)} PROFITABLE ARB(S) FOUND\n")
        for opp in profitable[:5]:
            lines.append(f"**{opp.kalshi_market['title'][:70]}**")
            lines.append(f"• Buy YES on **{opp.buy_yes_on.upper()}** @ {opp.yes_price:.1%}")
            lines.append(f"• Buy NO on **{opp.buy_no_on.upper()}** @ {opp.no_price:.1%}")
            lines.append(f"• Net profit: **{opp.net_spread:.2%}** (${100 * opp.net_spread:.2f} per $100)")
            lines.append(f"• Match confidence: {opp.similarity:.0%}")
            lines.append("")
    
    if near_arb:
        lines.append(f"## ⚠️ {len(near_arb)} Near-Arb (fees make it marginal)")
        for opp in near_arb[:3]:
            lines.append(f"• {opp.kalshi_market['title'][:60]} | spread: {1-opp.gross_spread:.2%} gross")

    lines.append(f"\n_Scanned at {opportunities[0].detected_at}_")

    message = "\n".join(lines)
    if len(message) > 1900:
        message = message[:1900] + "..."

    try:
        requests.post(webhook_url, json={"content": message}, timeout=10)
    except Exception as e:
        print(f"Discord alert failed: {e}")
