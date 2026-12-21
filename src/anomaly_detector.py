import duckdb
import pandas as pd

try:
    from sklearn.ensemble import IsolationForest
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False

DB_PATH = "data/finops_warehouse.duckdb"


def detect_cost_anomalies(
    z_threshold: float = 1.8, contamination: float = 0.05
) -> None:
    """Detect daily cloud spend anomalies using Z-score + Isolation Forest."""
    con = duckdb.connect(DB_PATH)

    query = """
        SELECT
            CAST(ChargePeriodStart AS DATE) AS charge_date,
            ProviderName,
            ServiceName,
            CustomerTier,
            ROUND(SUM(EffectiveCost), 2) AS daily_cost
        FROM focus_billing
        GROUP BY 1, 2, 3, 4
        ORDER BY 1, 2, 3, 4
    """
    df = con.execute(query).df()

    if df.empty:
        print("No records found in focus_billing.")
        con.close()
        return

    # Compute baseline mean & std per (Provider, Service, Tier)
    stats = (
        df.groupby(["ProviderName", "ServiceName", "CustomerTier"])["daily_cost"]
        .agg(baseline_mean="mean", baseline_std="std")
        .reset_index()
    )
    df = df.merge(
        stats, on=["ProviderName", "ServiceName", "CustomerTier"], how="left"
    )
    df["baseline_std"] = df["baseline_std"].fillna(0)

    # Calculate Z-score safely
    df["z_score"] = df.apply(
        lambda r: (r["daily_cost"] - r["baseline_mean"]) / r["baseline_std"]
        if r["baseline_std"] > 0
        else 0.0,
        axis=1,
    )
    df["abs_z"] = df["z_score"].abs()
    df["is_z_anomaly"] = df["z_score"] > z_threshold
    df["cost_delta"] = (df["daily_cost"] - df["baseline_mean"]).round(2)

    # Isolation Forest anomaly detection (with safe fallback if OS blocks sklearn DLL)
    if HAS_SKLEARN:
        iso = IsolationForest(
            n_estimators=100,
            contamination=contamination,
            random_state=42,
        )
        features = df[["daily_cost", "cost_delta"]]
        df["iso_flag"] = iso.fit_predict(features)
        df["iso_score"] = iso.decision_function(features).round(4)
        df["is_iso_anomaly"] = df["iso_flag"] == -1
        iso_mode = "sklearn IsolationForest"
    else:
        # Pure-pandas fallback using IQR on cost_delta
        q1 = df["cost_delta"].quantile(0.25)
        q3 = df["cost_delta"].quantile(0.75)
        iqr = q3 - q1
        upper_bound = q3 + 1.5 * iqr
        df["is_iso_anomaly"] = df["cost_delta"] > upper_bound
        df["iso_flag"] = df["is_iso_anomaly"].apply(lambda x: -1 if x else 1)
        df["iso_score"] = (upper_bound - df["cost_delta"]).round(4)
        iso_mode = "IQR fallback (sklearn DLL blocked by OS policy)"

    # Combined anomaly flag & severity
    df["is_anomaly"] = df["is_z_anomaly"] | df["is_iso_anomaly"]
    df["severity"] = df.apply(
        lambda r: "CRITICAL"
        if r["z_score"] > 2.5 or (r["is_z_anomaly"] and r["is_iso_anomaly"])
        else (
            "HIGH"
            if r["is_z_anomaly"]
            else ("MEDIUM" if r["is_iso_anomaly"] else "NORMAL")
        ),
        axis=1,
    )

    # Save full anomaly table into DuckDB
    con.register("anomalies_df", df)
    con.execute(
        "CREATE OR REPLACE TABLE cost_anomalies AS SELECT * FROM anomalies_df"
    )

    flagged = df[df["is_anomaly"]].sort_values("z_score", ascending=False)
    z_count = int(df["is_z_anomaly"].sum())
    iso_count = int(df["is_iso_anomaly"].sum())

    print(f"Anomaly detection complete ({iso_mode}). Total rows analyzed: {len(df)}")
    print(f"Z-score spikes (Z > {z_threshold}): {z_count}")
    print(f"Isolation/Outlier anomalies: {iso_count}")
    print(f"Total flagged anomalies: {len(flagged)}")

    if not flagged.empty:
        print("\nTop 10 Detected Cost Spikes:")
        print(
            flagged[[
                "charge_date",
                "ProviderName",
                "ServiceName",
                "CustomerTier",
                "daily_cost",
                "baseline_mean",
                "z_score",
                "iso_score",
                "severity",
            ]]
            .head(10)
            .to_string(index=False)
        )

    con.close()


if __name__ == "__main__":
    detect_cost_anomalies()