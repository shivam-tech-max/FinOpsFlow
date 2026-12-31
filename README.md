#FinOpsFlow
Cloud Cost Intelligence & Unit Economics Engine - Data Analytics Internship Project (Batch-24).
## Quick Run & Final Review Checklist
- **Run Pipeline:** `python src/pipeline_runner.py`
- **Launch Dashboard:** `streamlit run app.py` (opens on `http://localhost:8501`)
- **Completed:** AWS & Azure mock billing ingestion, DuckDB warehouse (`data/finops_warehouse.duckdb`), FOCUS 1.0 normalization, dbt models, anomaly detection with webhook alerts, and Streamlit dashboard.
## Architecture Flow
1. **Ingestion:** Mock AWS & Azure billing datasets + DAU telemetry loaded into DuckDB (`data/finops_warehouse.duckdb`).
2. **Normalization & Modeling:** FOCUS 1.0 schema standardization and `dbt_finops` analytical views for daily spend and unit economics.
3. **Anomaly Detection:** Automated cost spike scanning in `src/anomaly_detector.py` with webhook alert payloads.
4. **Visualization:** Interactive Streamlit dashboard (`app.py`) with Overview Waterfall, Spend Flow Sankey, Unit Economics, and Anomalies tabs.
## Demo & Review Walkthrough
- **Pipeline Execution:** Run `python src/pipeline_runner.py` to generate AWS/Azure billing + DAU telemetry, normalize to FOCUS 1.0, and populate DuckDB (`data/finops_warehouse.duckdb`).
- **Interactive Dashboard:** Launch `streamlit run app.py` (`http://localhost:8501`) to explore Overview Waterfall, Cloud Spend Allocation Sankey, Unit Economics, and Anomaly Alerts.
## Tech Stack & Key Highlights
- **Core Stack:** Python, DuckDB, Pandas, dbt (`dbt_finops`), FOCUS 1.0, Streamlit.
- **Key Features:** Multi-cloud AWS/Azure billing normalization, DAU-based unit economics allocation, Z-score anomaly detection with webhook alerts, and interactive Sankey spend flow visualization.
## Data Quality & Validation
- **FOCUS 1.0 Alignment:** Verified unified billing column mapping across mock AWS and Azure datasets inside DuckDB (`data/finops_warehouse.duckdb`).
- **Pipeline Verification:** Tested end-to-end execution via `python src/pipeline_runner.py` and verified all analytical views (`vw_tier_margin_summary`, `vw_top_services`, `vw_anomalies_and_savings`) inside `app.py`.
## Future Enhancements
- **Live Cloud Integration:** Connect real-time AWS Cost and Usage Reports (CUR) and Azure Billing APIs to replace mock datasets.
- **Automated Alerting:** Integrate `src/anomaly_detector.py` webhook payloads directly with Slack or Microsoft Teams channels for instant cost-spike notifications.
-