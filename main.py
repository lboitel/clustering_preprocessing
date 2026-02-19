import argparse
import logging
from pathlib import Path

from pipeline import run


def _setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
        datefmt="%H:%M:%S",
    )


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a per-(ExchangeClient, date) feature matrix for clustering."
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=None,
        help="Root directory containing YYYY-MM-DD sub-folders (overrides config.py).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Path for the output CSV file (overrides config.py).",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable debug logging.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    _setup_logging(args.verbose)

    feature_df = run(data_dir=args.data_dir, output_path=args.output)
    print(feature_df.head().to_string())
