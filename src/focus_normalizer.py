import os
import duckdb
from setup_duckdb import initialize_warehouse


def normalize_to_focus(db_path: str = "data/finops_warehouse.duckdb") -> None:
    """Standardize raw AWS CUR and Azure billing tables into unified FinOps FOCUS 1.0 schema."""
    if not os.path.exists(db_path):
        print("DuckDB warehouse not found. Initializing warehouse first...")
        initialize_warehouse(db_path)

    con = duckdb.connect(db_path)

    # Create unified FOCUS 1.0 table combining AWS CUR and Azure billing records
    con.execute("""
        CREATE OR REPLACE TABLE focus_billing AS
        SELECT
            "identity/LineItemId" AS ChargeId,
            CAST("lineItem/UsageStartDate" AS DATE) AS ChargePeriodStart,
            'AWS' AS ProviderName,
            "lineItem/UsageAccountId" AS SubAccountId,
            CASE
                WHEN "lineItem/ProductCode" IN ('AmazonEC2', 'AmazonEKS', 'AWSLambda') THEN 'Compute'
                WHEN "lineItem/ProductCode" = 'AmazonRDS' THEN 'Database'
                WHEN "lineItem/ProductCode" = 'AmazonS3' THEN 'Storage'
                ELSE 'Other'
            END AS ServiceCategory,
            "lineItem/ProductCode" AS ServiceName,
            "lineItem/UsageAmount" AS ConsumedQuantity,
            "lineItem/UnblendedCost" AS EffectiveCost,
            "lineItem/CurrencyCode" AS BillingCurrency,
            "resourceTags/user:tier" AS CustomerTier
        FROM raw_aws_cur
        UNION ALL
        SELECT
            "RecordId" AS ChargeId,
            CAST("Date" AS DATE) AS ChargePeriodStart,
            'Azure' AS ProviderName,
            "SubscriptionId" AS SubAccountId,
            CASE
                WHEN "MeterCategory" IN ('Virtual Machines', 'Azure Kubernetes Service') THEN 'Compute'
                WHEN "MeterCategory" = 'Azure SQL Database' THEN 'Database'
                WHEN "MeterCategory" = 'Storage Accounts' THEN 'Storage'
                ELSE 'Other'
            END AS ServiceCategory,
            "MeterCategory" AS ServiceName,
            "ConsumedQuantity" AS ConsumedQuantity,
            "CostInBillingCurrency" AS EffectiveCost,
            "BillingCurrency" AS BillingCurrency,
            "Tags_Tier" AS CustomerTier
        FROM raw_azure_billing;
    """)

    # Financial reconciliation check: raw spend vs unified FOCUS EffectiveCost
    raw_total = con.execute("""
        SELECT ROUND(
            (SELECT SUM("lineItem/UnblendedCost") FROM raw_aws_cur) +
            (SELECT SUM("CostInBillingCurrency") FROM raw_azure_billing),
            2
        )
    """).fetchone()[0]

    focus_stats = con.execute("""
        SELECT COUNT(*), ROUND(SUM(EffectiveCost), 2)
        FROM focus_billing
    """).fetchone()

    total_rows, focus_total = focus_stats
    variance = round(abs(raw_total - focus_total), 4)

    print(f"Unified 'focus_billing' table created with {total_rows:,} rows.")
    print(f"Reconciliation Check -> Raw Total: ${raw_total:,.2f} | FOCUS Total: ${focus_total:,.2f} | Variance: ${variance:.4f}")

    # Cross-cloud breakdown by standardized ServiceCategory and CustomerTier
    breakdown = con.execute("""
        SELECT
            ServiceCategory,
            CustomerTier,
            COUNT(*) AS line_items,
            ROUND(SUM(EffectiveCost), 2) AS total_effective_cost
        FROM focus_billing
        GROUP BY 1, 2
        ORDER BY total_effective_cost DESC;
    """).fetchall()

    print(f"\n{'ServiceCategory':<18} | {'CustomerTier':<14} | {'Line Items':>10} | {'EffectiveCost (USD)':>20}")
    print("-" * 70)
    for category, tier, items, cost in breakdown:
        print(f"{category:<18} | {tier:<14} | {items:>10,} | ${cost:>19,.2f}")

    con.close()


if __name__ == "__main__":
    normalize_to_focus()