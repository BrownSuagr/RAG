#!/usr/bin/env python3
"""Create jpkb table and import FAQ CSV into MySQL."""
from __future__ import annotations

import argparse
import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from domain.faq import MySQLClient  # noqa: E402
from shared.config import config  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed FAQ table from CSV")
    parser.add_argument(
        "--csv",
        default="",
        help="Path to CSV (columns: 学科名称, 问题, 答案). Default: data/faq/faq.csv",
    )
    args = parser.parse_args()

    csv_path = args.csv or os.path.join(config.FAQ_DATA_DIR, "faq.csv")
    if not os.path.isfile(csv_path):
        print(f"FAQ CSV not found: {csv_path}")
        print("Place a file at data/faq/faq.csv, or use samples/faq/JP学科知识问答.csv with --csv")
        return 1

    client = MySQLClient()
    try:
        client.create_table()
        client.insert_data(csv_path)
        print(f"Imported FAQ from {csv_path}")
        return 0
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())