# Prediction Market Arb Scanner 🔀

Automatically detects arbitrage opportunities between **Kalshi** and **Polymarket** — two prediction markets that often price the same event differently.

## How It Works

When the same event (e.g. "Will the Fed cut rates in June?") is priced at different odds on Kalshi vs Polymarket, you can buy YES on the cheaper platform and NO on the other. If the combined cost is less than $1.00, you're guaranteed to profit regardless of the outcome.

**Example:**
```
Kalshi:      "Fed cuts June" YES @ 42¢
Polymarket:  "Fed cuts June" YES @ 58¢  → NO @ 42¢

Buy YES on Kalshi  @ $0.42
Buy NO  on Poly    @ $0.42
Total cost:          $0.84
Guaranteed payout:   $1.00
Gross profit:        $0.16 (19%)
Net after ~3% fees:  $0.13 (15%)
```

## Setup

```bash
git clone https://github.com/yourusername/prediction-arb.git
cd prediction-arb

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Add Discord webhook if you want alerts (optional)
```

## Usage

```bash
# One-time scan (print results to terminal)
python main.py scan

# Continuous monitoring every 5 minutes
python main.py monitor

# Lower the threshold to see near-arb opportunities
python main.py scan --min-spread 0.01

# Faster monitoring
python main.py monitor --interval 2
```

## Requirements

- **No API key needed** for read-only scanning (Kalshi + Polymarket are both free)
- **Kalshi account** + **Polymarket account** (with USDC) to actually trade when an arb is found
- **Only execute trades when net spread > fees (~3%)** — don't trade marginal opportunities

## Architecture

```
prediction-arb/
├── main.py              # Entry point (scan / monitor)
├── src/
│   ├── kalshi.py        # Kalshi REST API client
│   ├── polymarket.py    # Polymarket Gamma + CLOB API client
│   ├── matcher.py       # Cross-platform market matching (keyword similarity)
│   ├── arb_detector.py  # Arbitrage math + opportunity detection
│   └── alerter.py       # Discord webhook alerts
├── .env.example
└── requirements.txt
```

## ⚠️ Disclaimer

This tool is for educational and research purposes. Prediction markets involve financial risk. Always verify arb opportunities manually before trading. Not financial advice.

## License

MIT
