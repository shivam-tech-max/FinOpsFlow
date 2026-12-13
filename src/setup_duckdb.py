import os
import time
import duckdb
from generate_mock_billing import main as generate_billing_files


def initialize_warehouse(db_path: str = "data/finops_warehouse.duckdb") -> None:
    """Create local DuckDB OLAP warehouse, load Parquet billing files, and benchmark queries."""
    aws_parquet = "data/raw/aws_cur_mock.parquet"
    azure_parquet = "data/raw/azure_billing_mock.parquet"

    if not (os.path.exists(aws_parquet) and os.path.exists(azure_parquet)):
        print("Raw Parquet files not found. Generating mock AWS & Azure datasets first...")
        generate_billing_files()

    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    con = duckdb.connect(db_path)

    # Create raw OLAP tables directly from Parquet files
    con.execute(f"""
        CREATE OR REPLACE TABLE raw_aws_cur AS
        SELECT * FROM read_parquet('{aws_parquet}');
    """)

    con.execute(f"""
        CREATE OR REPLACE TABLE raw_azure_billing AS
        SELECT * FROM read_parquet('{azure_parquet}');
    """)

    aws_rows = con.execute("SELECT COUNT(*) FROM raw_aws_cur").fetchone()[0]
    azure_rows = con.execute("SELECT COUNT(*) FROM raw_azure_billing").fetchone()[0]
    print(f"Loaded {aws_rows:,} rows into 'raw_aws_cur' and {azure_rows:,} rows into 'raw_azure_billing'.")

    # Benchmark sub-second OLAP aggregation query across 200,000 raw records
    start_time = time.perf_counter()
    summary = con.execute("""
        SELECT
            'AWS' AS cloud_provider,
            "lineItem/ProductCode" AS service_name,
            COUNT(*) AS record_count,
            ROUND(SUM("lineItem/UnblendedCost"), 2) AS total_spend_usd
        FROM raw_aws_cur
        GROUP BY 1, 2
        UNION ALL
        SELECT
            'Azure' AS cloud_provider,
            "MeterCategory" AS service_name,
            COUNT(*) AS record_count,
            ROUND(SUM("CostInBillingCurrency"), 2) AS total_spend_usd
        FROM raw_azure_billing
        GROUP BY 1, 2
        ORDER BY total_spend_usd DESC;
    """).fetchall()
    elapsed_ms = (time.perf_counter() - start_time) * 1000

    print(f"\nOLAP Aggregation Query completed in {elapsed_ms:.2f} ms (Sub-second target < 1000 ms):")
    print(f"{'Provider':<10} | {'Service':<28} | {'Records':>8} | {'Total Spend (USD)':>18}")
    print("-" * 72)
    for provider, service, count, spend in summary:
        print(f"{provider:<10} | {service:<28} | {count:>8,} | ${spend:>17,.2f}")

    con.close()
    print(f"\nDuckDB warehouse saved locally at: {db_path}")


if __name__ == "__main__":
    initialize_warehouse()