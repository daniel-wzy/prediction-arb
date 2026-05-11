#!/usr/bin/env python3
"""
Prediction Market Arbitrage Scanner
Scans Kalshi and Polymarket for pricing inefficiencies

Usage:
    python main.py scan          # One-time scan, print results
    python main.py monitor       # Continuous scan every 5 minutes
    python main.py scan --min-spread 0.02  # Lower threshold
"""
import argparse
import time
import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

from src.kalshi import KalshiClient
from src.polymarket import PolymarketClient
from src.matcher import find_matches
from src.arb_detector import scan_for_arb
from src.alerter import send_discord_alert

DISCORD_WEBHOOK = os.getenv("DISCORD_WEBHOOK_URL", "")
KALSHI_API_KEY = os.getenv("KALSHI_API_KEY", "")

def run_scan(min_spread: float = 0.03, verbose: bool = True) -> list:
    """Run one scan cycle"""
    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Fetching markets...")

    # Fetch from both platforms
    kalshi = KalshiClient(api_key=KALSHI_API_KEY if KALSHI_API_KEY else None)
    poly = PolymarketClient()

    k_raw = kalshi.get_markets(limit=200)
    p_raw = poly.get_markets(limit=200)

    print(f"  Kalshi: {len(k_raw)} markets | Polymarket: {len(p_raw)} markets")

    # Normalize
    k_markets = [m for m in (kalshi.parse_market(r) for r in k_raw) if m]
    p_markets = [m for m in (poly.parse_market(r) for r in p_raw) if m]

    print(f"  Parsed: {len(k_markets)} Kalshi | {len(p_markets)} Polymarket")

    # Match equivalent markets
    matched = find_matches(k_markets, p_markets)
    print(f"  Matched pairs: {len(matched)}")

    if verbose and matched:
        print("\n  Top matches:")
        for k, p, score in matched[:5]:
            print(f"    [{score:.0%}] K: {k['title'][:45]}")
            print(f"          P: {p['title'][:45]}")

    # Detect arb
    opportunities = scan_for_arb(matched, min_net_spread=min_spread)

    profitable = [o for o in opportunities if o.is_profitable]
    near_arb = [o for o in opportunities if not o.is_profitable and o.gross_spread < 1.0]

    print(f"\n{'='*60}")
    print(f"RESULTS: {len(profitable)} profitable | {len(near_arb)} near-arb")
    print(f"{'='*60}")

    if profitable:
        print("\n🟢 PROFITABLE ARB OPPORTUNITIES:")
        for opp in profitable:
            print(f"\n{opp.summary}")
    elif near_arb:
        print("\n⚠️ NEAR-ARB (fees make marginal, watch these):")
        for opp in near_arb[:5]:
            print(f"\n{opp.summary}")
    else:
        print("\nNo arbitrage opportunities found in this scan.")
        print("Markets are efficiently priced right now.")

    # Alert Discord if profitable
    if profitable and DISCORD_WEBHOOK:
        send_discord_alert(profitable, DISCORD_WEBHOOK)
        print(f"\n✅ Discord alert sent for {len(profitable)} opportunities")

    return opportunities

def monitor(min_spread: float = 0.03, interval_minutes: int = 5):
    """Run continuous monitoring"""
    print(f"🔀 Prediction Market Arb Scanner — Continuous Mode")
    print(f"Scanning every {interval_minutes} minutes | Min spread: {min_spread:.1%}")
    print("Press Ctrl+C to stop\n")

    while True:
        try:
            run_scan(min_spread=min_spread)
            print(f"\nNext scan in {interval_minutes} minutes...")
            time.sleep(interval_minutes * 60)
        except KeyboardInterrupt:
            print("\nStopped.")
            break
        except Exception as e:
            print(f"Scan error: {e}")
            time.sleep(60)

def main():
    parser = argparse.ArgumentParser(description="Prediction Market Arb Scanner")
    parser.add_argument("command", choices=["scan", "monitor"], default="scan", nargs="?")
    parser.add_argument("--min-spread", type=float, default=0.03,
                        help="Minimum net spread to report (default: 0.03 = 3%%)")
    parser.add_argument("--interval", type=int, default=5,
                        help="Monitor interval in minutes (default: 5)")
    parser.add_argument("--quiet", action="store_true", help="Less output")
    args = parser.parse_args()

    if args.command == "monitor":
        monitor(min_spread=args.min_spread, interval_minutes=args.interval)
    else:
        run_scan(min_spread=args.min_spread, verbose=not args.quiet)

if __name__ == "__main__":
    main()
