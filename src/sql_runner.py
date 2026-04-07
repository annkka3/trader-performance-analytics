from __future__ import annotations

import duckdb
import pandas as pd

from src.config import DATA_DIR, DB_PATH, OUTPUT_DIR, SQL_DIR


TABLE_FILES = {
    "traders": DATA_DIR / "traders.csv",
    "accounts": DATA_DIR / "accounts.csv",
    "daily_performance": DATA_DIR / "daily_performance.csv",
    "trade_level_summary": DATA_DIR / "trade_level_summary.csv",
    "behavioral_flags": DATA_DIR / "behavioral_flags.csv",
}

QUERY_OUTPUTS = {
    "01_performance_by_funded_status.sql": "performance_by_funded_status.csv",
    "02_payout_exposure_by_segment.sql": "payout_exposure_by_segment.csv",
    "03_regime_performance_comparison.sql": "regime_performance_comparison.csv",
    "04_behavior_flags_and_outcomes.sql": "behavior_flags_and_outcomes.csv",
    "05_candidate_trader_archetype_summaries.sql": "candidate_trader_archetype_summaries.csv",
    "06_quality_tier_economics.sql": "quality_tier_economics.csv",
}


def build_warehouse() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    connection = duckdb.connect(DB_PATH.as_posix())
    try:
        for table_name, file_path in TABLE_FILES.items():
            connection.execute(
                f"""
                CREATE OR REPLACE TABLE {table_name} AS
                SELECT *
                FROM read_csv_auto('{file_path.as_posix()}', HEADER = TRUE);
                """
            )
    finally:
        connection.close()


def run_sql_queries() -> dict[str, pd.DataFrame]:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    results: dict[str, pd.DataFrame] = {}
    connection = duckdb.connect(DB_PATH.as_posix(), read_only=False)
    try:
        for sql_file, output_name in QUERY_OUTPUTS.items():
            query = (SQL_DIR / sql_file).read_text()
            frame = connection.execute(query).df()
            frame.to_csv(OUTPUT_DIR / output_name, index=False)
            results[output_name] = frame
    finally:
        connection.close()
    return results


def main() -> None:
    build_warehouse()
    run_sql_queries()


if __name__ == "__main__":
    main()
