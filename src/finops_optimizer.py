import duckdb
import pandas as pd

DB_PATH = "data/finops_warehouse.duckdb"


def generate_optimization_recommendations() -> None:
  """Generate FinOps right-sizing and cost-saving recommendations."""
  con = duckdb.connect(DB_PATH)

  query = """
        SELECT
            ProviderName,
            ServiceName,
            CustomerTier,
            ROUND(SUM(EffectiveCost), 2) AS total_spend,
            ROUND(AVG(EffectiveCost), 4) AS avg_record_cost,
            COUNT(*) AS record_count
        FROM focus_billing
        GROUP BY 1, 2, 3
        ORDER BY total_spend DESC
    """
  df = con.execute(query).df()

  if df.empty:
    print("No records found in focus_billing.")
    con.close()
    return

  def recommend(row):
    svc = str(row["ServiceName"]).lower()
    if "virtual machines" in svc or "ec2" in svc:
      return "Right-size underutilized instances / Reserve 1-yr Savings Plan", 0.22
    elif "kubernetes" in svc or "eks" in svc or "aks" in svc:
      return "Enable cluster autoscaling & spot node pools", 0.25
    elif "rds" in svc or "sql" in svc or "database" in svc:
      return "Switch dev/test DBs to serverless & tune storage tier", 0.18
    elif "lambda" in svc or "function" in svc:
      return "Optimize memory allocation & reduce cold-start overhead", 0.12
    else:
      return "Review lifecycle policies & remove idle resources", 0.10

  recs = df.apply(recommend, axis=1)
  df["recommendation"] = [r[0] for r in recs]
  df["estimated_savings_pct"] = [r[1] for r in recs]
  df["estimated_savings_usd"] = (
      df["total_spend"] * df["estimated_savings_pct"]
  ).round(2)
  df["priority"] = df["estimated_savings_usd"].apply(
      lambda s: "HIGH" if s > 5000 else ("MEDIUM" if s > 1500 else "LOW")
  )

  con.register("opt_df", df)
  con.execute(
      "CREATE OR REPLACE TABLE optimization_recommendations AS SELECT * FROM"
      " opt_df"
  )

  total_potential_savings = df["estimated_savings_usd"].sum()
  print(f"Optimization scan complete. Analyzed {len(df)} service-tier groups.")
  print(f"Total estimated savings potential: ${total_potential_savings:,.2f}\n")
  print("Top 8 Recommendations:")
  print(
      df[[
          "ProviderName",
          "ServiceName",
          "CustomerTier",
          "total_spend",
          "estimated_savings_usd",
          "priority",
          "recommendation",
      ]]
      .head(8)
      .to_string(index=False)
  )

  con.close()


if __name__ == "__main__":
  generate_optimization_recommendations()