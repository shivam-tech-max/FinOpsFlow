import duckdb
import pandas as pd

DB_PATH = "data/finops_warehouse.duckdb"


def detect_cost_anomalies(z_threshold: float = 1.8) -> None:
  """Detect daily cloud spend anomalies per service and provider using Z-score."""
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
  df["is_anomaly"] = df["z_score"] > z_threshold
  df["severity"] = df["z_score"].apply(
      lambda z: "CRITICAL"
      if z > 2.5
      else ("HIGH" if z > z_threshold else "NORMAL")
  )
  df["cost_delta"] = (df["daily_cost"] - df["baseline_mean"]).round(2)

  # Save full anomaly table into DuckDB
  con.register("anomalies_df", df)
  con.execute(
      "CREATE OR REPLACE TABLE cost_anomalies AS SELECT * FROM anomalies_df"
  )

  flagged = df[df["is_anomaly"]].sort_values("z_score", ascending=False)

  print(f"Anomaly detection complete. Total rows analyzed: {len(df)}")
  print(f"Flagged cost spikes (Z > {z_threshold}): {len(flagged)}")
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
            "severity",
        ]]
        .head(10)
        .to_string(index=False)
    )

  con.close()


if __name__ == "__main__":
  detect_cost_anomalies()