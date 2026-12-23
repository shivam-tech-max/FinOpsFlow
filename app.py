import os
import duckdb
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st
import json
from pathlib import Path
st.set_page_config(
    page_title="FinOpsFlow — Cloud Cost Intelligence",
    page_icon="💸",
    layout="wide",
)

DB_PATH = "data/finops_warehouse.duckdb"
EXPORT_DIR = "data/exports"


@st.cache_data(ttl=300)
def load_view(view_name: str) -> pd.DataFrame:
    """Load data directly from DuckDB dbt views (PDF compliant), fallback to CSV exports."""
    if os.path.exists(DB_PATH):
        try:
            con = duckdb.connect(DB_PATH, read_only=True)
            df = con.execute(f"SELECT * FROM {view_name}").df()
            con.close()
            return df
        except Exception as e:
            st.warning(f"DuckDB read failed for `{view_name}`, trying CSV fallback. ({e})")

    csv_path = os.path.join(EXPORT_DIR, f"{view_name}.csv")
    if os.path.exists(csv_path):
        return pd.read_csv(csv_path)

    return pd.DataFrame()


@st.cache_data(ttl=300)
def load_sankey_data() -> pd.DataFrame:
    """Build Provider -> Service -> CustomerTier flow from focus_billing in DuckDB."""
    if os.path.exists(DB_PATH):
        try:
            con = duckdb.connect(DB_PATH, read_only=True)
            query = """
                SELECT
                    ProviderName,
                    ServiceName,
                    CustomerTier,
                    ROUND(SUM(EffectiveCost), 2) AS total_cost
                FROM focus_billing
                GROUP BY 1, 2, 3
                HAVING total_cost > 0
            """
            df = con.execute(query).df()
            con.close()
            return df
        except Exception:
            pass
    return pd.DataFrame()


@st.cache_data(ttl=300)
def load_anomalies_table() -> pd.DataFrame:
    """Load full cost_anomalies table if present in DuckDB."""
    if os.path.exists(DB_PATH):
        try:
            con = duckdb.connect(DB_PATH, read_only=True)
            df = con.execute(
                "SELECT * FROM cost_anomalies WHERE is_anomaly = TRUE ORDER BY z_score DESC"
            ).df()
            con.close()
            return df
        except Exception:
            pass
    return load_view("vw_anomalies_and_savings")


# --- Header ---
st.title("💸 FinOpsFlow — Cloud Cost Intelligence & Unit Economics")
source_label = "DuckDB Warehouse (dbt views)" if os.path.exists(DB_PATH) else "CSV Exports Fallback"
st.caption(f"Data Source: **{source_label}** | FOCUS 1.0 Standardized Schema")

# --- Load Data ---
df_daily = load_view("vw_daily_spend_by_provider")
df_services = load_view("vw_top_services_spend")
df_tiers = load_view("vw_tier_margin_summary")
df_anom_summary = load_view("vw_anomalies_and_savings")
df_sankey = load_sankey_data()
df_anomalies = load_anomalies_table()

if df_daily.empty and df_services.empty and df_tiers.empty:
    st.error("No data found. Run `python src/pipeline_runner.py` and `dbt run` first.")
    st.stop()

# --- Tabs ---
tab_overview, tab_sankey, tab_unit, tab_anomalies = st.tabs(
    ["📊 Overview & Waterfall", "🔀 Spend Flow (Sankey)", "💰 Unit Economics", "🚨 Anomalies"]
)

# ---------------- TAB 1: OVERVIEW & WATERFALL ----------------
with tab_overview:
    col1, col2, col3, col4 = st.columns(4)

    cost_col = next((c for c in df_daily.columns if "cost" in c.lower() or "spend" in c.lower()), None)
    total_spend = df_daily[cost_col].sum() if cost_col else 0.0
    col1.metric("Total Cloud Spend", f"${total_spend:,.2f}")
    col2.metric("Tracked Services", f"{len(df_services)}")
    col3.metric("Customer Tiers", f"{len(df_tiers)}")
    col4.metric("Flagged Anomalies", f"{len(df_anomalies)}")

    st.subheader("Daily Cloud Spend by Provider")
    if not df_daily.empty:
        date_col = df_daily.columns[0]
        prov_col = next((c for c in df_daily.columns if "provider" in c.lower()), None)
        if prov_col and cost_col:
            df_daily_agg = (
                df_daily.groupby([date_col, prov_col], as_index=False)[cost_col]
                .sum()
                .sort_values(date_col)
            )
            fig_daily = px.line(
                df_daily_agg,
                x=date_col,
                y=cost_col,
                color=prov_col,
                markers=True,
                title="Daily EffectiveCost Trend",
            )
            st.plotly_chart(fig_daily, use_container_width=True)
        else:
            st.dataframe(df_daily, use_container_width=True)

    st.subheader("Waterfall Chart — Spend Allocation by Top Services")
    if not df_services.empty:
        svc_col = next((c for c in df_services.columns if "service" in c.lower()), df_services.columns[0])
        svc_cost_col = next(
            (c for c in df_services.columns if "cost" in c.lower() or "spend" in c.lower()),
            df_services.columns[-1],
        )
        top_n = (
            df_services.groupby(svc_col, as_index=False)[svc_cost_col]
            .sum()
            .sort_values(svc_cost_col, ascending=False)
            .head(8)
        )
        wf_labels = list(top_n[svc_col].astype(str)) + ["Total"]
        wf_values = list(top_n[svc_cost_col].astype(float)) + [0]
        wf_measures = ["relative"] * len(top_n) + ["total"]

        fig_wf = go.Figure(
            go.Waterfall(
                name="Service Spend",
                orientation="v",
                measure=wf_measures,
                x=wf_labels,
                y=wf_values,
                textposition="outside",
                connector={"line": {"color": "rgb(100, 100, 100)"}},
            )
        )
        fig_wf.update_layout(title="Cloud Spend Waterfall (Top 8 Services)", showlegend=False)
        st.plotly_chart(fig_wf, use_container_width=True)
# ---------------- TAB 2: SANKEY ----------------
with tab_sankey:
    st.subheader("Cloud Spend Allocation Sankey Diagram")
    st.caption("Flow: Cloud Provider → Service → Customer Tier")

    if not df_sankey.empty:
        # Build unique node list
        providers = sorted(df_sankey["ProviderName"].astype(str).unique().tolist())
        services = sorted(df_sankey["ServiceName"].astype(str).unique().tolist())
        tiers = sorted(df_sankey["CustomerTier"].astype(str).unique().tolist())

        nodes = providers + services + tiers
        node_idx = {name: i for i, name in enumerate(nodes)}

        # Links: Provider -> Service
        p_s = df_sankey.groupby(["ProviderName", "ServiceName"], as_index=False)["total_cost"].sum()
        # Links: Service -> CustomerTier
        s_t = df_sankey.groupby(["ServiceName", "CustomerTier"], as_index=False)["total_cost"].sum()

        sources = [node_idx[r] for r in p_s["ProviderName"]] + [node_idx[r] for r in s_t["ServiceName"]]
        targets = [node_idx[r] for r in p_s["ServiceName"]] + [node_idx[r] for r in s_t["CustomerTier"]]
        values = p_s["total_cost"].tolist() + s_t["total_cost"].tolist()

        fig_sankey = go.Figure(
            data=[
                go.Sankey(
                    node=dict(pad=18, thickness=20, line=dict(color="black", width=0.5), label=nodes),
                    link=dict(source=sources, target=targets, value=values),
                )
            ]
        )
        fig_sankey.update_layout(title_text="Total Cloud Spend → Business Unit / Customer Tier", height=550)
        st.plotly_chart(fig_sankey, use_container_width=True)
    else:
        st.info("Sankey diagram requires `focus_billing` table in `data/finops_warehouse.duckdb`.")

# ---------------- TAB 3: UNIT ECONOMICS ----------------
with tab_unit:
    st.subheader("Customer Tier Margin & Unit Economics Summary")
    if not df_tiers.empty:
        st.dataframe(df_tiers, use_container_width=True)
        tier_col = next((c for c in df_tiers.columns if "tier" in c.lower()), df_tiers.columns[0])
        num_cols = df_tiers.select_dtypes(include="number").columns.tolist()
        if num_cols:
            metric_choice = st.selectbox("Select metric to visualize by tier:", num_cols)
            fig_tier = px.bar(
                df_tiers,
                x=tier_col,
                y=metric_choice,
                color=tier_col,
                title=f"{metric_choice} by {tier_col}",
            )
            st.plotly_chart(fig_tier, use_container_width=True)
    else:
        st.info("No tier margin summary data found.")

# ---------------- TAB 4: ANOMALIES ----------------
with tab_anomalies:
    st.subheader("Detected Cloud Cost Anomalies")
    if not df_anomalies.empty:
        if "severity" in df_anomalies.columns:
            severities = sorted(df_anomalies["severity"].dropna().unique().tolist())
            selected_sev = st.multiselect("Filter by Severity:", severities, default=severities)
            filtered = df_anomalies[df_anomalies["severity"].isin(selected_sev)]
        else:
            filtered = df_anomalies

        st.write(f"Showing **{len(filtered)}** flagged records")
        st.dataframe(filtered, use_container_width=True)

        if not df_anom_summary.empty:
            st.subheader("dbt Anomaly & Savings Summary (`vw_anomalies_and_savings`)")
            st.dataframe(df_anom_summary, use_container_width=True)
    else:
        st.info("No anomaly records found. Run `python src/anomaly_detector.py` first.")
        st.divider()
    st.subheader("Latest Webhook Alert Payload")

    alert_log_path = Path("data/anomaly_alerts.log")
    if alert_log_path.exists():
        lines = [line.strip() for line in alert_log_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        if lines:
            latest_alert = json.loads(lines[-1])
            st.caption(f"Last alert triggered at: {latest_alert.get('timestamp_utc', 'N/A')}")
            st.json(latest_alert)
        else:
            st.info("Webhook alert log is empty. Run `python src/anomaly_detector.py` to generate an alert.")
    else:
        st.info("No webhook alert log found yet. Run `python src/anomaly_detector.py` first.")