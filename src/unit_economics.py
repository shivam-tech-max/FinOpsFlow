import os
import duckdb
from generate_dau_telemetry import generate_telemetry


def compute_unit_economics(db_path: str = "data/finops_warehouse.duckdb") -> None:
    """Join normalized FOCUS cloud billing with DAU telemetry to compute customer unit economics."""
    if not os.path.exists(db_path):
        generate_telemetry(db_path)

    con = duckdb.connect(db_path)

    tables = {row[0] for row in con.execute("SHOW TABLES;").fetchall()}
    if "focus_billing" not in tables or "app_telemetry" not in tables:
        con.close()
        generate_telemetry(db_path)
        con = duckdb.connect(db_path)

    # Create analytical unit economics table joining daily tier spend with daily active users
    con.execute("""
        CREATE OR REPLACE TABLE unit_economics_daily AS
        WITH daily_tier_spend AS (
            SELECT
                ChargePeriodStart AS UsageDate,
                CustomerTier,
                ROUND(SUM(EffectiveCost), 4) AS DailyCloudCostUSD,
                COUNT(*) AS LineItemCount
            FROM focus_billing
            GROUP BY 1, 2
        )
        SELECT
            t.UsageDate,
            t.CustomerTier,
            t.DailyActiveUsers,
            t.ApiRequests,
            t.ActiveStorageGB,
            COALESCE(s.DailyCloudCostUSD, 0.0) AS DailyCloudCostUSD,
            ROUND(COALESCE(s.DailyCloudCostUSD, 0.0) / NULLIF(t.DailyActiveUsers, 0), 6) AS CostPerDAU_USD,
            ROUND((COALESCE(s.DailyCloudCostUSD, 0.0) / NULLIF(t.ApiRequests, 0)) * 1000, 6) AS CostPer1kApiCalls_USD,
            ROUND(COALESCE(s.DailyCloudCostUSD, 0.0) / NULLIF(t.ActiveStorageGB, 0), 6) AS CostPerGB_USD
        FROM app_telemetry t
        LEFT JOIN daily_tier_spend s
            ON t.UsageDate = s.UsageDate
            AND t.CustomerTier = s.CustomerTier
        ORDER BY t.UsageDate, t.CustomerTier;
    """)

    # Tier-level profitability & margin burn benchmark (Monthly ARPU assumptions: Free $0, Standard $29, Premium $149)
    summary = con.execute("""
        SELECT
            CustomerTier,
            ROUND(SUM(DailyCloudCostUSD), 2) AS total_30d_cost,
            ROUND(AVG(DailyActiveUsers), 0) AS avg_dau,
            ROUND(AVG(CostPerDAU_USD), 4) AS avg_cost_per_dau,
            ROUND(AVG(CostPer1kApiCalls_USD), 4) AS avg_cost_per_1k_api,
            CASE CustomerTier
                WHEN 'free' THEN 0.00
                WHEN 'standard' THEN 29.00
                WHEN 'premium' THEN 149.00
                ELSE 0.00
            END AS monthly_arpu_usd
        FROM unit_economics_daily
        GROUP BY 1
        ORDER BY total_30d_cost DESC;
    """).fetchall()

    print("Computed 30-day Unit Economics & Tier Margin Burn in 'unit_economics_daily':\n")
    print(
        f"{'CustomerTier':<12} | {'30D Cloud Cost':>15} | {'Avg DAU':>9} | "
        f"{'Cost/DAU':>10} | {'Cost/1K API':>12} | {'30D Est. Rev':>13} | {'Gross Margin':>12}"
    )
    print("-" * 98)

    for tier, total_cost, avg_dau, cost_dau, cost_1k_api, monthly_arpu in summary:
        est_revenue = round(float(avg_dau) * float(monthly_arpu), 2)
        if est_revenue > 0:
            margin_pct = f"{((est_revenue - float(total_cost)) / est_revenue) * 100:.1f}%"
        else:
            margin_pct = "BURN (Free)"
        print(
            f"{tier:<12} | ${total_cost:>14,.2f} | {int(avg_dau):>9,} | "
            f"${cost_dau:>9.4f} | ${cost_1k_api:>11.4f} | ${est_revenue:>12,.2f} | {margin_pct:>12}"
        )

    con.close()


if __name__ == "__main__":
    compute_unit_economics()