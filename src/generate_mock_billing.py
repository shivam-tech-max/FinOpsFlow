import os
import duckdb


def generate_aws_cur(con: duckdb.DuckDBPyConnection, output_path: str, num_rows: int = 100000) -> int:
    """Generate obfuscated mock AWS Cost & Usage Report (CUR) records in Parquet using DuckDB."""
    query = f"""
    COPY (
        WITH base AS (
            SELECT
                i AS row_id,
                DATE '2026-11-01' + CAST((hash(i * 17) % 30 + 30) % 30 AS INTEGER) AS usage_date,
                CASE (hash(i * 31) % 3 + 3) % 3
                    WHEN 0 THEN '111122223333'
                    WHEN 1 THEN '444455556666'
                    ELSE '777788889999'
                END AS account_id,
                CASE (hash(i * 43) % 10 + 10) % 10
                    WHEN 0 THEN 'AmazonEC2'
                    WHEN 1 THEN 'AmazonEC2'
                    WHEN 2 THEN 'AmazonEC2'
                    WHEN 3 THEN 'AmazonEC2'
                    WHEN 4 THEN 'AmazonRDS'
                    WHEN 5 THEN 'AmazonRDS'
                    WHEN 6 THEN 'AmazonS3'
                    WHEN 7 THEN 'AmazonS3'
                    WHEN 8 THEN 'AWSLambda'
                    ELSE 'AmazonEKS'
                END AS product_code,
                ROUND(0.5 + ((hash(i * 59) % 10000 + 10000) % 10000) / 100.0, 4) AS usage_amount,
                CASE (hash(i * 71) % 4 + 4) % 4
                    WHEN 0 THEN 'free'
                    WHEN 1 THEN 'standard'
                    WHEN 2 THEN 'standard'
                    ELSE 'premium'
                END AS user_tier
            FROM range({num_rows}) AS t(i)
        )
        SELECT
            'aws-li-' || LPAD(CAST(row_id AS VARCHAR), 7, '0') AS "identity/LineItemId",
            usage_date AS "lineItem/UsageStartDate",
            account_id AS "lineItem/UsageAccountId",
            product_code AS "lineItem/ProductCode",
            usage_amount AS "lineItem/UsageAmount",
            ROUND(
                usage_amount * CASE product_code
                    WHEN 'AmazonEC2' THEN 0.096
                    WHEN 'AmazonRDS' THEN 0.145
                    WHEN 'AmazonEKS' THEN 0.110
                    ELSE 0.023
                END,
                6
            ) AS "lineItem/UnblendedCost",
            'USD' AS "lineItem/CurrencyCode",
            user_tier AS "resourceTags/user:tier"
        FROM base
    ) TO '{output_path}' (FORMAT PARQUET);
    """
    con.execute(query)
    return con.execute(f"SELECT COUNT(*) FROM '{output_path}'").fetchone()[0]


def generate_azure_billing(con: duckdb.DuckDBPyConnection, output_path: str, num_rows: int = 100000) -> int:
    """Generate obfuscated mock Azure Consumption billing records in Parquet using DuckDB."""
    query = f"""
    COPY (
        WITH base AS (
            SELECT
                i AS row_id,
                DATE '2026-11-01' + CAST((hash(i * 23) % 30 + 30) % 30 AS INTEGER) AS billing_date,
                CASE (hash(i * 37) % 3 + 3) % 3
                    WHEN 0 THEN 'sub-prod-01'
                    WHEN 1 THEN 'sub-analytics-02'
                    ELSE 'sub-core-03'
                END AS subscription_id,
                CASE (hash(i * 47) % 10 + 10) % 10
                    WHEN 0 THEN 'Virtual Machines'
                    WHEN 1 THEN 'Virtual Machines'
                    WHEN 2 THEN 'Virtual Machines'
                    WHEN 3 THEN 'Virtual Machines'
                    WHEN 4 THEN 'Azure SQL Database'
                    WHEN 5 THEN 'Azure SQL Database'
                    WHEN 6 THEN 'Storage Accounts'
                    WHEN 7 THEN 'Storage Accounts'
                    ELSE 'Azure Kubernetes Service'
                END AS meter_category,
                ROUND(1.0 + ((hash(i * 61) % 9900 + 9900) % 9900) / 100.0, 4) AS consumed_qty,
                CASE (hash(i * 79) % 4 + 4) % 4
                    WHEN 0 THEN 'free'
                    WHEN 1 THEN 'standard'
                    WHEN 2 THEN 'standard'
                    ELSE 'premium'
                END AS tags_tier
            FROM range({num_rows}) AS t(i)
        )
        SELECT
            'az-rec-' || LPAD(CAST(row_id AS VARCHAR), 7, '0') AS "RecordId",
            billing_date AS "Date",
            subscription_id AS "SubscriptionId",
            meter_category AS "MeterCategory",
            consumed_qty AS "ConsumedQuantity",
            ROUND(
                consumed_qty * CASE meter_category
                    WHEN 'Virtual Machines' THEN 0.102
                    WHEN 'Azure SQL Database' THEN 0.160
                    WHEN 'Azure Kubernetes Service' THEN 0.115
                    ELSE 0.020
                END,
                6
            ) AS "CostInBillingCurrency",
            'USD' AS "BillingCurrency",
            tags_tier AS "Tags_Tier"
        FROM base
    ) TO '{output_path}' (FORMAT PARQUET);
    """
    con.execute(query)
    return con.execute(f"SELECT COUNT(*) FROM '{output_path}'").fetchone()[0]


def main():
    os.makedirs("data/raw", exist_ok=True)
    con = duckdb.connect(":memory:")

    aws_path = "data/raw/aws_cur_mock.parquet"
    azure_path = "data/raw/azure_billing_mock.parquet"

    aws_count = generate_aws_cur(con, aws_path, num_rows=100000)
    azure_count = generate_azure_billing(con, azure_path, num_rows=100000)

    print(f"Saved {aws_count:,} AWS CUR rows -> {aws_path}")
    print(f"Saved {azure_count:,} Azure billing rows -> {azure_path}")


if __name__ == "__main__":
    main()