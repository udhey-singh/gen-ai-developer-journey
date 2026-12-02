"""Benchmark CSV COPY vs binary COPY for an 11-column retail sales schema.

Uses the project's uv environment (`uv sync --locked --all-groups`) and
PostgreSQL connection settings from the environment or `.env`
(DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, and DB_NAME or DB_MAINTENANCE_NAME).

The benchmark creates TEMP tables only. No permanent table is changed.

Examples:
    uv run python benchmarks/benchmark_csv_vs_binary_copy.py --output benchmarks/benchmark_csv_vs_binary_copy_results.csv
    uv run python benchmarks/benchmark_csv_vs_binary_copy.py --rows 10000,100000 --repeats 3
    uv run python benchmarks/benchmark_csv_vs_binary_copy.py --rows 500000 --repeats 5 --chunksize 10000
"""

from __future__ import annotations

import argparse
import os
import random
import time
from decimal import Decimal
from pathlib import Path

import numpy as np
import pandas as pd
import psycopg
from dotenv import load_dotenv
from psycopg import sql

DB_COLUMNS = [
    "transaction_id",
    "customer_id",
    "category",
    "item",
    "price_per_unit",
    "quantity",
    "total_spent",
    "payment_method",
    "location",
    "transaction_date",
    "discount_applied",
]

# These types are declared in the same order as DB_COLUMNS.
BINARY_TYPES = [
    "text",
    "text",
    "text",
    "text",
    "numeric",
    "int4",
    "numeric",
    "text",
    "text",
    "date",
    "bool",
]

TABLE_DEFINITION = """
    transaction_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    category TEXT,
    item TEXT,
    price_per_unit NUMERIC CHECK (price_per_unit >= 0),
    quantity INTEGER CHECK (quantity > 0),
    total_spent NUMERIC CHECK (total_spent >= 0),
    payment_method TEXT,
    location TEXT,
    transaction_date DATE,
    discount_applied BOOLEAN
"""

TEXT_INDEXES = {0, 1, 2, 3, 7, 8}
NUMERIC_INDEXES = {4, 6}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--rows",
        default="10000,100000,500000",
        help="Comma-separated row counts (default: 10000,100000,500000).",
    )
    parser.add_argument(
        "--repeats", type=int, default=3,
        help="Measured repetitions per method and dataset (default: 3).",
    )
    parser.add_argument(
        "--chunksize", type=int, default=10_000,
        help="Pandas CSV formatting chunk size (default: 10000).",
    )
    parser.add_argument(
        "--output", default="benchmark_csv_vs_binary_copy_results.csv",
        help="CSV path for individual timing results.",
    )
    args = parser.parse_args()
    try:
        args.row_counts = [int(item.strip()) for item in args.rows.split(",")]
    except ValueError as exc:
        parser.error(f"--rows must be comma-separated positive integers: {exc}")
    if not args.row_counts or any(n <= 0 for n in args.row_counts):
        parser.error("all row counts must be positive")
    if args.repeats < 1:
        parser.error("--repeats must be at least 1")
    if args.chunksize < 1:
        parser.error("--chunksize must be positive")
    return args


def make_data(n_rows: int, seed: int = 20261024) -> pd.DataFrame:
    """Create a deterministic, CSV-like DataFrame with the project's 11 columns."""
    rng = np.random.default_rng(seed + n_rows)

    transaction_ids = pd.Series(
        [f"TX{i:09d}" for i in range(n_rows)], dtype="string"
    )
    customer_ids = pd.Series(
        [f"C{i % max(1, n_rows // 5):08d}" for i in range(n_rows)], dtype="string"
    )
    categories = pd.Series(
        rng.choice(
            [
                "Electric household essentials", "Furniture", "Food",
                "Milk Products", "Butchers", "Beverages",
                "Computers and electric accessories", "Patisserie",
            ],
            size=n_rows,
        ),
        dtype="string",
    )
    items = pd.Series(
        rng.choice(["Milk 1.5L", "Rice 5kg", "Bread", "Apples", "Chair"], size=n_rows),
        dtype="string",
    )
    prices_np = rng.uniform(0.25, 500.0, size=n_rows)
    quantities_np = rng.integers(1, 13, size=n_rows)
    totals_np = prices_np * quantities_np

    price_per_unit = pd.Series(prices_np, dtype="float64")
    quantity = pd.Series(quantities_np, dtype="Int64")
    total_spent = pd.Series(totals_np, dtype="float64")
    payment_methods = pd.Series(
        rng.choice(["Cash", "Digital Wallet", "Credit Card"], size=n_rows),
        dtype="string",
    )
    locations = pd.Series(rng.choice(["Online", "In-store"], size=n_rows), dtype="string")
    transaction_dates = pd.Series(
        pd.Timestamp("2026-01-01")
        + pd.to_timedelta(rng.integers(0, 365, size=n_rows), unit="D"),
        dtype="datetime64[s]",
    )
    discount_applied = pd.Series(rng.choice([True, False], size=n_rows), dtype="boolean")

    # Add realistic missing values to nullable columns. Required identifiers remain present.
    for series in [categories, items, price_per_unit, quantity, total_spent,
                   payment_methods, locations, transaction_dates, discount_applied]:
        missing_mask = rng.random(n_rows) < 0.05
        series.loc[missing_mask] = pd.NaT if pd.api.types.is_datetime64_any_dtype(series.dtype) else pd.NA

    return pd.DataFrame(
        {
            "Transaction ID": transaction_ids,
            "Customer ID": customer_ids,
            "Category": categories,
            "Item": items,
            "Price Per Unit": price_per_unit,
            "Quantity": quantity,
            "Total Spent": total_spent,
            "Payment Method": payment_methods,
            "Location": locations,
            "Transaction Date": transaction_dates,
            "Discount Applied": discount_applied,
        }
    )


def copy_statement(table_name: str, *, binary: bool) -> sql.Composed:
    columns = sql.SQL(", ").join(sql.Identifier(name) for name in DB_COLUMNS)
    fmt = sql.SQL("FORMAT BINARY") if binary else sql.SQL("FORMAT CSV, NULL ''")
    return sql.SQL("COPY {} ({}) FROM STDIN WITH ({})").format(
        sql.Identifier(table_name), columns, fmt
    )


def python_value_for_binary(value: object, column_index: int) -> object:
    """Convert pandas scalars to values with appropriate binary COPY types."""
    if pd.isna(value):
        return None
    if column_index in NUMERIC_INDEXES:
        # PostgreSQL NUMERIC binary adaptation is decimal-based. str(float) uses
        # Python's shortest round-trippable representation of the pandas float.
        return Decimal(str(value))
    if column_index == 5:  # quantity -> PostgreSQL int4
        return int(value)
    if column_index == 9:  # pandas Timestamp -> Python date for PostgreSQL DATE
        return pd.Timestamp(value).date()
    if column_index == 10:  # discount_applied -> bool
        return bool(value)
    if column_index in TEXT_INDEXES:
        return str(value)
    raise AssertionError(f"unexpected column index: {column_index}")


def load_csv(conn: psycopg.Connection, table_name: str, data: pd.DataFrame,
             chunksize: int) -> float:
    statement = copy_statement(table_name, binary=False)
    started = time.perf_counter()
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(sql.SQL("TRUNCATE TABLE {}").format(sql.Identifier(table_name)))
            with cur.copy(statement) as copy:
                data.to_csv(
                    copy,
                    index=False,
                    header=False,
                    na_rep="",
                    chunksize=chunksize,
                    date_format="%Y-%m-%d",
                    lineterminator="\n",
                )
    return time.perf_counter() - started


def load_binary(conn: psycopg.Connection, table_name: str, data: pd.DataFrame) -> float:
    statement = copy_statement(table_name, binary=True)
    started = time.perf_counter()
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(sql.SQL("TRUNCATE TABLE {}").format(sql.Identifier(table_name)))
            with cur.copy(statement) as copy:
                # Binary COPY is type-sensitive; tell Psycopg the exact target types.
                copy.set_types(BINARY_TYPES)
                for row in data.itertuples(index=False, name=None):
                    copy.write_row(
                        tuple(python_value_for_binary(value, i) for i, value in enumerate(row))
                    )
    return time.perf_counter() - started


def verify_loaded(conn: psycopg.Connection, table_name: str, data: pd.DataFrame) -> None:
    """Verify row count and per-column SQL NULL counts against the DataFrame."""
    null_count_expressions = sql.SQL(", ").join(
        sql.SQL("COUNT(*) FILTER (WHERE {} IS NULL)").format(sql.Identifier(name))
        for name in DB_COLUMNS
    )
    query = sql.SQL("SELECT COUNT(*), {} FROM {}").format(
        null_count_expressions, sql.Identifier(table_name)
    )
    with conn.cursor() as cur:
        cur.execute(query)
        result = cur.fetchone()
    conn.commit()

    actual_rows = result[0]
    expected_rows = len(data)
    if actual_rows != expected_rows:
        raise RuntimeError(
            f"{table_name}: expected {expected_rows} rows, found {actual_rows}"
        )

    actual_nulls = list(result[1:])
    expected_nulls = [int(value) for value in data.isna().sum().tolist()]
    if actual_nulls != expected_nulls:
        details = dict(zip(DB_COLUMNS, zip(expected_nulls, actual_nulls)))
        raise RuntimeError(
            f"{table_name}: SQL NULL counts differ from DataFrame missing counts: {details}"
        )


def verify_tables_equivalent(
    conn: psycopg.Connection, csv_table: str, binary_table: str
) -> None:
    """Ensure CSV and binary COPY stored equivalent rows, including NULLs."""
    query = sql.SQL(
        "SELECT COUNT(*) FROM ("
        "(SELECT * FROM {} EXCEPT ALL SELECT * FROM {}) "
        "UNION ALL "
        "(SELECT * FROM {} EXCEPT ALL SELECT * FROM {})"
        ") AS differences"
    ).format(
        sql.Identifier(csv_table), sql.Identifier(binary_table),
        sql.Identifier(binary_table), sql.Identifier(csv_table),
    )
    with conn.cursor() as cur:
        cur.execute(query)
        differences = cur.fetchone()[0]
    conn.commit()
    if differences:
        raise RuntimeError(
            f"CSV and binary COPY produced {differences} differing rows"
        )


def make_temp_table(conn: psycopg.Connection, table_name: str) -> None:
    query = sql.SQL("CREATE TEMP TABLE {} ({}) ON COMMIT PRESERVE ROWS").format(
        sql.Identifier(table_name), sql.SQL(TABLE_DEFINITION)
    )
    with conn.cursor() as cur:
        cur.execute(query)
    conn.commit()


def main() -> None:
    args = parse_args()
    load_dotenv()

    dbname = os.getenv("DB_NAME") or os.getenv("DB_MAINTENANCE_NAME", "postgres")
    user = os.getenv("DB_USER", "postgres")
    if not dbname or not user:
        raise SystemExit("Set DB_NAME and DB_USER (and your other DB_* connection settings) in the environment or .env file.")

    connect_kwargs = {
        "dbname": dbname,
        "user": user,
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "5432")),
        "password": os.getenv("DB_PASSWORD"),
        "connect_timeout": 10,
    }

    csv_table = "bench_sales_csv"
    binary_table = "bench_sales_binary"
    all_results: list[dict[str, object]] = []
    rng = random.Random(312)

    with psycopg.connect(**connect_kwargs) as conn:
        version_row = conn.execute("SELECT version(), current_database()").fetchone()
        print(f"PostgreSQL: {version_row[0]}")
        print(f"Database: {version_row[1]}")
        print(f"Pandas: {pd.__version__}; NumPy: {np.__version__}; Psycopg: {psycopg.__version__}")
        make_temp_table(conn, csv_table)
        make_temp_table(conn, binary_table)

        for row_count in args.row_counts:
            data = make_data(row_count)
            print(f"\nDataset: {row_count:,} rows × {len(data.columns)} columns")

            # Warm up both paths on a small subset; timings are not recorded.
            warmup = data.iloc[: min(2_000, row_count)]
            load_csv(conn, csv_table, warmup, args.chunksize)
            verify_loaded(conn, csv_table, warmup)
            load_binary(conn, binary_table, warmup)
            verify_loaded(conn, binary_table, warmup)

            method_order = ["csv", "binary"] * args.repeats
            rng.shuffle(method_order)
            method_trials = {"csv": 0, "binary": 0}
            for method in method_order:
                method_trials[method] += 1
                trial_index = method_trials[method]
                if method == "csv":
                    elapsed = load_csv(conn, csv_table, data, args.chunksize)
                    verify_loaded(conn, csv_table, data)
                else:
                    elapsed = load_binary(conn, binary_table, data)
                    verify_loaded(conn, binary_table, data)

                rows_per_second = row_count / elapsed if elapsed else float("inf")
                all_results.append(
                    {
                        "rows": row_count,
                        "method": method,
                        "trial": trial_index,
                        "seconds_including_truncate_and_commit": elapsed,
                        "rows_per_second": rows_per_second,
                    }
                )
                print(f"  trial {trial_index:02d} {method:6s}: {elapsed:.3f}s ({rows_per_second:,.0f} rows/s)")

            verify_tables_equivalent(conn, csv_table, binary_table)
            print("  Correctness check: CSV and binary tables match, including SQL NULLs.")

    results = pd.DataFrame(all_results)
    output_path = Path(args.output)
    results.to_csv(output_path, index=False)

    print("\nMedian results")
    summary_rows: list[dict[str, object]] = []
    for row_count in args.row_counts:
        sample = results[results["rows"] == row_count]
        medians = sample.groupby("method")["seconds_including_truncate_and_commit"].median()
        csv_median = float(medians["csv"])
        binary_median = float(medians["binary"])
        if binary_median < csv_median:
            winner = "binary"
            speedup = csv_median / binary_median
        else:
            winner = "csv"
            speedup = binary_median / csv_median
        summary_rows.append(
            {
                "rows": row_count,
                "csv_median_seconds": csv_median,
                "binary_median_seconds": binary_median,
                "faster_method_in_this_run": winner,
                "speed_ratio": speedup,
            }
        )
        print(
            f"  {row_count:>9,} rows | CSV {csv_median:.3f}s | "
            f"Binary {binary_median:.3f}s | {winner} faster by {speedup:.2f}x"
        )

    summary_path = output_path.with_name(output_path.stem + "_summary.csv")
    pd.DataFrame(summary_rows).to_csv(summary_path, index=False)
    print(f"\nDetailed results: {output_path.resolve()}")
    print(f"Summary results:  {summary_path.resolve()}")
    print("Both methods loaded and verified the expected row counts.")
    print("Note: binary path converts pandas numeric floats to Decimal(str(value)) for PostgreSQL NUMERIC.")


if __name__ == "__main__":
    main()
