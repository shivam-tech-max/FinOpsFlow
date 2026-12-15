import os
import random
import duckdb
from focus_normalizer import normalize_to_focus


def generate_telemetry(db_path: str = "data/finops_warehouse.duckdb") -> None:
    """Generate daily customer tier telemetry (DAU, API calls, storage) and load into DuckDB."""
    if not os.path.exists(db_path):
        print("DuckDB warehouse not found. Running FOCUS normalization pipeline first...")
        normalize_to_focus(db_path)

    con = duckdb.connect(db_path)

    # Fetch distinct billing dates from normalized focus_billing table
    dates = [
        row[0]
        for row in con.execute(
            "SELECT DISTINCT ChargePeriodStart FROM focus_billing ORDER BY ChargePeriodStart;"
        ).fetchall()
    ]

    if not dates:
        con.close()
        normalize_to_focus(db_path)
        con = duckdb.connect(db_path)
        dates = [
            row[0]
            for row in con.execute(
                "SELECT DISTINCT ChargePeriodStart FROM focus_billing ORDER BY ChargePeriodStart;"
            ).fetchall()
        ]

    random.seed(42)

    # Tier baselines: (base_dau, avg_calls_per_user, avg_gb_per_user)
    tier_profiles = {
        "free": (12500, 18, 0.05),
        "standard": (4200, 95, 0.45),
        "premium": (950, 340, 1.80),
    }

    telemetry_rows = []
    for day_idx, usage_date in enumerate(dates):
        # Gradual organic growth + slight weekend dip
        growth_factor = 1.0 + (day_idx * 0.0025)
        weekend_factor = 0.88 if usage_date.weekday() >= 5 else 1.0

        for tier, (base_dau, calls_per_user, gb_per_user) in tier_profiles.items():
            noise = random.uniform(0.92, 1.08)
            dau = int(round(base_dau * growth_factor * weekend_factor * noise))
            api_calls = int(round(dau * calls_per_user * random.uniform(0.95, 1.05)))
            storage_gb = round(dau * gb_per_user * random.uniform(0.96, 1.04), 2)
            telemetry_rows.append((usage_date, tier, dau, api_calls, storage_gb))

    con.execute("""
        CREATE OR REPLACE TABLE app_telemetry (
            UsageDate DATE,
            CustomerTier VARCHAR,
            DailyActiveUsers INTEGER,
            ApiRequests BIGINT,
            ActiveStorageGB DOUBLE
        );
    """)

    con.executemany(
        "INSERT INTO app_telemetry VALUES (?, ?, ?, ?, ?);",
        telemetry_rows,
    )

    summary = con.execute("""
        SELECT
            CustomerTier,
            COUNT(*) AS active_days,
            ROUND(AVG(DailyActiveUsers), 0) AS avg_dau,
            SUM(ApiRequests) AS total_api_requests,
            ROUND(AVG(ActiveStorageGB), 2) AS avg_storage_gb
        FROM app_telemetry
        GROUP BY 1
        ORDER BY avg_dau DESC;
    """).fetchall()

    print(f"Loaded {len(telemetry_rows):,} telemetry records across {len(dates)} days into 'app_telemetry'.")
    print(f"\n{'CustomerTier':<14} | {'Days':>6} | {'Avg DAU':>10} | {'Total API Calls':>18} | {'Avg Storage (GB)':>18}")
    print("-" * 76)
    for tier, days, avg_dau, total_calls, avg_gb in summary:
        print(f"{tier:<14} | {days:>6} | {int(avg_dau):>10,} | {int(total_calls):>18,} | {avg_gb:>17,.2f}")

    con.close()


if __name__ == "__main__":
    generate_telemetry()