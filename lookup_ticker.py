"""
Utility script — find the right yfinance ticker for a symbol.
=============================================================
Usage:
    python lookup_ticker.py XTZ5
    python lookup_ticker.py XTZ5 IRM9 FCE1
"""

import sys
import yfinance as yf


def search(query: str) -> None:
    print(f"\n--- Results for '{query}' ---")
    results = yf.Search(query, max_results=5).quotes
    if not results:
        print("  No results found.")
        return
    for r in results:
        print(
            f"  ticker : {r.get('symbol', 'N/A'):<20}"
            f"  name   : {r.get('shortname') or r.get('longname', 'N/A'):<35}"
            f"  type   : {r.get('quoteType', 'N/A'):<15}"
            f"  exchange: {r.get('exchange', 'N/A')}"
        )


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python lookup_ticker.py SYMBOL [SYMBOL2 ...]")
        sys.exit(1)

    for symbol in sys.argv[1:]:
        search(symbol)
