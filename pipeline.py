import logging
from pathlib import Path

import pandas as pd

from config import CLIENT_COLUMN, DATE_COLUMN, OUTPUT_PATH
from features import get_all_features
from loader import load_all_data

logger = logging.getLogger(__name__)


def _compute_features_for_group(group: pd.DataFrame) -> dict:
    """Apply every registered feature function to *group* and merge results."""
    row: dict = {}
    for fn in get_all_features():
        try:
            result = fn(group)
            row.update(result)
        except Exception as exc:
            logger.warning("Feature '%s' failed: %s", fn.__name__, exc)
    return row


def build_feature_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """
    Group *df* by (CLIENT_COLUMN, DATE_COLUMN) and compute all registered
    features for each group.

    Returns a DataFrame with one row per (ExchangeClient, date).
    """
    feature_fns = get_all_features()
    if not feature_fns:
        raise ValueError(
            "No feature functions are registered. "
            "Add at least one @feature function in features.py."
        )

    logger.info(
        "Computing %d feature(s) for %d unique clients across %d dates…",
        len(feature_fns),
        df[CLIENT_COLUMN].nunique(),
        df[DATE_COLUMN].nunique(),
    )

    rows = []
    for (client, date), group in df.groupby([CLIENT_COLUMN, DATE_COLUMN]):
        row = {CLIENT_COLUMN: client, DATE_COLUMN: date}
        row.update(_compute_features_for_group(group))
        rows.append(row)

    feature_df = pd.DataFrame(rows).sort_values(
        [CLIENT_COLUMN, DATE_COLUMN]
    ).reset_index(drop=True)

    logger.info("Feature matrix shape: %s", feature_df.shape)
    return feature_df


def save_features(feature_df: pd.DataFrame, output_path: Path = OUTPUT_PATH) -> None:
    """Save the feature matrix to a CSV file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    feature_df.to_csv(output_path, index=False)
    logger.info("Feature matrix saved to %s", output_path.resolve())


def run(data_dir: Path | None = None, output_path: Path | None = None) -> pd.DataFrame:
    """
    Full pipeline:
      1. Load all Excel files from the date folders.
      2. Compute features per (ExchangeClient, date).
      3. Save the result to CSV.

    Returns the feature DataFrame for further inspection.
    """
    from config import DATA_DIR

    data_dir = data_dir or DATA_DIR
    output_path = output_path or OUTPUT_PATH

    raw_df = load_all_data(data_dir)
    feature_df = build_feature_matrix(raw_df)
    save_features(feature_df, output_path)
    return feature_df
