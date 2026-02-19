"""
Market data reader.
=============================================================
This module loads the pre-fetched prices JSON and exposes a
simple get_price() helper for use inside feature functions.

To generate or refresh the JSON file, run:
    python fetch_market_data.py
"""

import json
import logging
from functools import lru_cache
from pathlib import Path

import pandas as pd

from config import PRICES_PATH

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Symbol mapping — add your contracts here
# key  : symbol as it appears in your Excel files
# value: corresponding yfinance ticker
# ---------------------------------------------------------------------------
SYMBOL_MAP: dict[str, str] = {
    # "XTZ5": "XTZ5.PA",
    # "IRM9": "IRM9.PA",
}


@lru_cache(maxsize=1)
def load_prices(path: Path = PRICES_PATH) -> dict:
    """Load the prices JSON file into memory (cached after first call)."""
    if not path.exists():
        raise FileNotFoundError(
            f"Prices file not found: {path.resolve()}\n"
            "Run `python fetch_market_data.py` to generate it."
        )
    with open(path) as f:
        data = json.load(f)
    logger.info("Loaded %d price entries from %s", len(data), path)
    return data


def get_price(symbol: str, date: pd.Timestamp) -> dict:
    """
    Return the price dict for a given symbol and date.

    Example return value:
        {"open_price": 101.5, "closing_price": 102.3}

    Returns an empty dict if the (symbol, date) pair is not found.
    """
    key = f"{symbol}-{date.strftime('%Y-%m-%d')}"
    return load_prices().get(key, {})
