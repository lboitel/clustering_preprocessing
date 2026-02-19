"""
Standalone script — fetch OHLC prices and save to JSON.
=============================================================
Scans every date folder, collects all unique (symbol, date) pairs,
downloads daily open/close from yfinance, and writes:

    output/prices.json
    {
        "XTZ5-2024-01-15": {"open_price": 101.5, "closing_price": 102.3},
        ...
    }

Usage:
    python fetch_market_data.py
    python fetch_market_data.py --data-dir /path/to/data --output prices.json
"""

import argparse
import json
import logging
from pathlib import Path

import pandas as pd
import yfinance as yf

from config import DATA_DIR, DATE_COLUMN, PRICES_PATH, SYMBOL_COLUMN
from loader import load_all_data
from market_data import SYMBOL_MAP

logger = logging.getLogger(__name__)


def _to_yf_ticker(symbol: str) -> str:
    return SYMBOL_MAP.get(symbol, symbol)


def _to_original_symbol(yf_ticker: str) -> str:
    reverse = {v: k for k, v in SYMBOL_MAP.items()}
    return reverse.get(yf_ticker, yf_ticker)


def _fetch_ohlc(symbols: list[str], dates: list[pd.Timestamp]) -> pd.DataFrame:
    """Download OHLC data from yfinance and return a long-format DataFrame."""
    yf_tickers = list({_to_yf_ticker(s) for s in symbols})
    start = min(dates).strftime("%Y-%m-%d")
    end = (max(dates) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")

    logger.info("Downloading OHLC for %d ticker(s) from %s to %s…", len(yf_tickers), start, end)
    raw = yf.download(yf_tickers, start=start, end=end, auto_adjust=True, progress=False)

    if raw.empty:
        logger.warning("yfinance returned no data.")
        return pd.DataFrame(columns=["symbol", "date", "open_price", "closing_price"])

    # Normalise to long format
    if isinstance(raw.columns, pd.MultiIndex):
        opens = raw["Open"]
        closes = raw["Close"]
    else:
        ticker = yf_tickers[0]
        opens = raw[["Open"]].rename(columns={"Open": ticker})
        closes = raw[["Close"]].rename(columns={"Close": ticker})

    opens_long = opens.reset_index().melt(id_vars="Date", var_name="yf_ticker", value_name="open_price")
    closes_long = closes.reset_index().melt(id_vars="Date", var_name="yf_ticker", value_name="closing_price")

    ohlc = opens_long.merge(closes_long, on=["Date", "yf_ticker"])
    ohlc["symbol"] = ohlc["yf_ticker"].map(_to_original_symbol)
    ohlc["date"] = pd.to_datetime(ohlc["Date"]).dt.normalize()
    ohlc = ohlc.dropna(subset=["open_price", "closing_price"])

    return ohlc[["symbol", "date", "open_price", "closing_price"]]


def build_prices_json(data_dir: Path, output_path: Path) -> dict:
    """Load raw data, fetch OHLC, and save the prices JSON."""
    df = load_all_data(data_dir)

    if SYMBOL_COLUMN not in df.columns:
        raise ValueError(
            f"Column '{SYMBOL_COLUMN}' not found in data. "
            "Check SYMBOL_COLUMN in config.py."
        )

    symbols = df[SYMBOL_COLUMN].dropna().unique().tolist()
    dates = df[DATE_COLUMN].dropna().unique().tolist()
    logger.info("Found %d unique symbols across %d dates.", len(symbols), len(dates))

    ohlc = _fetch_ohlc(symbols, dates)

    prices = {}
    for _, row in ohlc.iterrows():
        key = f"{row['symbol']}-{row['date'].strftime('%Y-%m-%d')}"
        prices[key] = {
            "open_price": round(float(row["open_price"]), 6),
            "closing_price": round(float(row["closing_price"]), 6),
        }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(prices, f, indent=2)

    logger.info("Saved %d price entries to %s", len(prices), output_path.resolve())
    return prices


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch OHLC prices and save to JSON.")
    parser.add_argument("--data-dir", type=Path, default=None)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("-v", "--verbose", action="store_true")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s  %(levelname)-8s  %(message)s",
        datefmt="%H:%M:%S",
    )
    build_prices_json(
        data_dir=args.data_dir or DATA_DIR,
        output_path=args.output or PRICES_PATH,
    )
