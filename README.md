# Clustering Preprocessing

A Python pipeline that builds a **per-(ExchangeClient, date) feature matrix** from daily trade dropcopy files, ready to feed into a clustering model.

---

## Table of contents

- [Project structure](#project-structure)
- [Data format expected](#data-format-expected)
- [Installation](#installation)
- [Configuration](#configuration)
- [Workflow](#workflow)
  - [Step 1 — Fetch market prices (optional)](#step-1--fetch-market-prices-optional)
  - [Step 2 — Build the feature matrix](#step-2--build-the-feature-matrix)
- [Adding features](#adding-features)
  - [Basic feature](#basic-feature)
  - [Feature using market prices](#feature-using-market-prices)
- [Finding the right yfinance ticker](#finding-the-right-yfinance-ticker)
- [CLI reference](#cli-reference)
- [Output](#output)

---

## Project structure

```
clustering_preprocessing/
│
├── config.py               # All paths and column name settings
├── features.py             # Your feature functions — edit this file
│
├── main.py                 # Entry point: runs the full pipeline
├── pipeline.py             # Orchestrates load → compute → save
├── loader.py               # Scans date folders and loads Excel files
│
├── fetch_market_data.py    # Standalone script: fetches OHLC and saves prices.json
├── market_data.py          # Loads prices.json and exposes get_price()
├── lookup_ticker.py        # Utility: find the right yfinance ticker for a symbol
│
└── README.md
```

---

## Data format expected

The pipeline expects a root data directory organised as one sub-folder per date:

```
data/
├── 2024-01-15/
│   └── trades.xlsx
├── 2024-01-16/
│   └── trades.xlsx
├── 2024-01-17/
│   └── trades.xlsx
...
```

Rules:
- Folder names must be **YYYY-MM-DD** (folders with any other name are skipped with a warning).
- Each folder must contain **exactly one `.xlsx` file** (if multiple are present, the first one is used and a warning is logged).
- Every Excel file must contain at minimum the column defined by `CLIENT_COLUMN` (default: `ExchangeClient`).

---

## Installation

```bash
pip install -r requirements.txt
```

`requirements.txt`:
```
pandas>=2.0
openpyxl>=3.1
yfinance>=0.2
```

---

## Configuration

All settings live in [`config.py`](config.py). Edit this file before running anything else.

| Variable | Default | Description |
|---|---|---|
| `DATA_DIR` | `data/` | Root directory containing the YYYY-MM-DD sub-folders |
| `OUTPUT_PATH` | `output/features.csv` | Where the feature matrix CSV is written |
| `CLIENT_COLUMN` | `"ExchangeClient"` | Column identifying clients in the Excel files |
| `DATE_COLUMN` | `"date"` | Date column added automatically by the loader (do not use this name in your Excel files) |
| `EXCEL_GLOB` | `"*.xlsx"` | Glob pattern to find the Excel file inside each date folder |
| `SYMBOL_COLUMN` | `"Symbol"` | Column containing market/instrument acronyms (e.g. `XTZ5`, `IRM9`) |
| `PRICES_PATH` | `output/prices.json` | Path to the pre-fetched OHLC prices file |

---

## Workflow

### Step 1 — Fetch market prices (optional)

This step is only needed if your features use open/close prices. It scans your data for all unique `(symbol, date)` pairs, downloads daily OHLC data from Yahoo Finance, and saves a local JSON file.

**Before running**, map your internal symbol names to their yfinance tickers in [`market_data.py`](market_data.py):

```python
SYMBOL_MAP: dict[str, str] = {
    "XTZ5": "XTZ5.PA",
    "IRM9": "IRM9.PA",
}
```

If you don't know the right ticker format, use the lookup utility (see [Finding the right yfinance ticker](#finding-the-right-yfinance-ticker)).

Then run:

```bash
python fetch_market_data.py
```

This produces `output/prices.json`:

```json
{
  "XTZ5-2024-01-15": {"open_price": 101.5, "closing_price": 102.3},
  "IRM9-2024-01-15": {"open_price": 55.2,  "closing_price": 54.8}
}
```

Re-run this script whenever your date range changes or new symbols appear in your data.

---

### Step 2 — Build the feature matrix

```bash
python main.py
```

This loads every Excel file, computes all registered features for each `(ExchangeClient, date)` group, and saves the result to `output/features.csv`.

---

## Adding features

All feature functions live in [`features.py`](features.py). The only rules are:

1. Accept a single `pd.DataFrame` argument — a slice containing all rows for **one client on one date**.
2. Return a `dict` mapping feature name(s) to value(s).
3. Decorate the function with `@feature`.

The pipeline picks up every registered function automatically.

### Basic feature

```python
@feature
def total_volume(group: pd.DataFrame) -> dict:
    return {"total_volume": group["Volume"].sum()}

@feature
def buy_ratio(group: pd.DataFrame) -> dict:
    return {"buy_ratio": (group["Side"] == "Buy").mean()}
```

### Feature using market prices

Make sure [`fetch_market_data.py`](#step-1--fetch-market-prices-optional) has been run first so that `output/prices.json` exists.

```python
from market_data import get_price

@feature
def open_close_spread(group: pd.DataFrame) -> dict:
    symbol = group["Symbol"].iloc[0]
    date   = group["date"].iloc[0]
    prices = get_price(symbol, date)  # {"open_price": ..., "closing_price": ...}
    spread = prices.get("closing_price", 0) - prices.get("open_price", 0)
    return {"open_close_spread": spread}
```

`get_price()` returns an empty dict `{}` if the symbol/date pair is not found in the JSON, so use `.get("key", fallback)` to handle missing data gracefully.

---

## Finding the right yfinance ticker

Yahoo Finance tickers for futures differ from internal exchange codes. Use the lookup utility to search by name:

```bash
python lookup_ticker.py XTZ5
python lookup_ticker.py XTZ5 IRM9 FCE1
```

Example output:

```
--- Results for 'XTZ5' ---
  ticker : XTZ5.PA             name : CAC 40 Future Dec 25        type : FUTURE     exchange: PAR
```

The **ticker** column is what goes into `SYMBOL_MAP` in [`market_data.py`](market_data.py). Common exchange suffixes:

| Exchange | Suffix | Example |
|---|---|---|
| Euronext Paris | `.PA` | `FCE1.PA` |
| Euronext Amsterdam | `.AS` | `FTI1.AS` |
| Euronext Brussels | `.BR` | — |
| London Stock Exchange | `.L` | — |
| CME / CBOT futures | `=F` | `ES=F`, `ZN=F` |

---

## CLI reference

### `main.py` — build the feature matrix

```
python main.py [--data-dir PATH] [--output PATH] [-v]
```

| Flag | Description |
|---|---|
| `--data-dir PATH` | Override `DATA_DIR` from `config.py` |
| `--output PATH` | Override `OUTPUT_PATH` from `config.py` |
| `-v / --verbose` | Enable debug-level logging |

### `fetch_market_data.py` — fetch OHLC prices

```
python fetch_market_data.py [--data-dir PATH] [--output PATH] [-v]
```

| Flag | Description |
|---|---|
| `--data-dir PATH` | Override `DATA_DIR` from `config.py` |
| `--output PATH` | Override `PRICES_PATH` from `config.py` |
| `-v / --verbose` | Enable debug-level logging |

### `lookup_ticker.py` — search for yfinance tickers

```
python lookup_ticker.py SYMBOL [SYMBOL2 ...]
```

---

## Output

### `output/features.csv`

One row per `(ExchangeClient, date)` pair. The first two columns are always the group keys; all subsequent columns are the features you defined in `features.py`.

```
ExchangeClient,date,trade_count,total_volume,buy_ratio,...
ClientA,2024-01-15,42,1500000,0.57,...
ClientA,2024-01-16,38,980000,0.45,...
ClientB,2024-01-15,17,430000,0.71,...
```

### `output/prices.json`

Intermediate file generated by `fetch_market_data.py`. Keys are `"{symbol}-{YYYY-MM-DD}"`.

```json
{
  "XTZ5-2024-01-15": {"open_price": 101.5, "closing_price": 102.3},
  "IRM9-2024-01-15": {"open_price": 55.2,  "closing_price": 54.8}
}
```
