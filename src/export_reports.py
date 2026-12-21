import os
import duckdb


def export_kpi_reports(db_path: str = "data/finops_warehouse.duckdb", out_dir: str = "data/exports") -> None:
    os.makedirs(out_dir, exist_ok=True)
    con = duckdb.connect(db_path, read_only=True)

    views_to_export = [
        "vw_daily_spend_by_provider",
        "vw_top_services_spend",
        "vw_tier_margin_summary",
        "vw_anomalies_and_savings",
    ]

    for view_name in views_to_export:
        out_path = os.path.join(out_dir, f"{view_name}.csv").replace("\\", "/")
        con.execute(f"COPY (SELECT * FROM {view_name}) TO '{out_path}' (HEADER, DELIMITER ',')")
        row_count = con.execute(f"SELECT COUNT(*) FROM {view_name}").fetchone()[0]
        print(f"Exported {view_name} -> {out_path} ({row_count} rows)")

    con.close()
    print(f"\nAll KPI exports saved in '{out_dir}/'")


if __name__ == "__main__":
    export_kpi_reports()