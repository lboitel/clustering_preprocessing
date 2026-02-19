import logging
from pathlib import Path

import pandas as pd

from config import CLIENT_COLUMN, DATA_DIR, DATE_COLUMN, EXCEL_GLOB

logger = logging.getLogger(__name__)


def _parse_date_folder(folder: Path) -> pd.Timestamp | None:
    """Return the date encoded in a YYYY-MM-DD folder name, or None if invalid."""
    try:
        return pd.Timestamp(folder.name)
    except ValueError:
        logger.warning("Skipping folder with non-date name: %s", folder.name)
        return None


def _load_single_folder(folder: Path, date: pd.Timestamp) -> pd.DataFrame | None:
    """Load the Excel file inside *folder* and attach the *date* column."""
    excel_files = list(folder.glob(EXCEL_GLOB))

    if not excel_files:
        logger.warning("No Excel file found in %s — skipping.", folder)
        return None

    if len(excel_files) > 1:
        logger.warning(
            "Multiple Excel files in %s — using the first one: %s",
            folder,
            excel_files[0].name,
        )

    path = excel_files[0]
    logger.info("Loading %s", path)

    df = pd.read_excel(path)

    if CLIENT_COLUMN not in df.columns:
        logger.error(
            "Column '%s' not found in %s. Available columns: %s",
            CLIENT_COLUMN,
            path,
            list(df.columns),
        )
        return None

    df[DATE_COLUMN] = date
    return df


def load_all_data(data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """
    Walk every YYYY-MM-DD sub-folder in *data_dir*, load its Excel file,
    and return a single concatenated DataFrame.

    The returned DataFrame always contains:
      - DATE_COLUMN  : the date parsed from the folder name
      - CLIENT_COLUMN: the original ExchangeClient column
      - all other columns from the Excel files
    """
    if not data_dir.exists():
        raise FileNotFoundError(f"Data directory not found: {data_dir.resolve()}")

    frames: list[pd.DataFrame] = []

    date_folders = sorted(
        (f for f in data_dir.iterdir() if f.is_dir()),
        key=lambda f: f.name,
    )

    if not date_folders:
        raise ValueError(f"No sub-folders found in {data_dir.resolve()}")

    for folder in date_folders:
        date = _parse_date_folder(folder)
        if date is None:
            continue

        df = _load_single_folder(folder, date)
        if df is not None:
            frames.append(df)

    if not frames:
        raise ValueError("No data could be loaded. Check your DATA_DIR and file names.")

    combined = pd.concat(frames, ignore_index=True)
    logger.info(
        "Loaded %d rows from %d date folders.", len(combined), len(frames)
    )
    return combined
