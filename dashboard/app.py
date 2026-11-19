"""Interactive Streamlit scenario simulator for the Sovereign Grid and Copper Index.

Allows macro portfolio managers and research analysts to override physical demand,
hardware lead time, permitting lag, and budget execution parameters in real time
and inspect updated country scores, grid capacity shortfalls, and copper balances.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from models.calculate_index import _aggregate_country_inputs, load_assumptions, normalize_bounded
from models.control_lag import compute_control_lag
from models.physics import compute_physical_requirements

st.set_page_config(
    page_title="Sovereign Grid and Copper Execution Gap Index",
    layout="wide",
)

ASSUMPTIONS_PATH = ROOT / "models" / "assumptions.json"
DEFAULT_DATA_DIR = ROOT / "data" / "processed"
FIXTURE_DATA_DIR = ROOT / "tests" / "fixtures" / "processed"


def _resolve_data_dir() -> tuple[Path, bool]:
    targets = DEFAULT_DATA_DIR / "country_targets.csv"
    if targets.exists() and len(pd.read_csv(targets)) > 0:
        return DEFAULT_DATA_DIR, False
    return FIXTURE_DATA_DIR, True


def main() -> None:
    st.title("Sovereign Grid and Copper Execution Gap Index (2026 to 2032)")
    st.caption(
        "Physical, electrical hardware, regulatory, fiscal, and social constraint model. "
        "Adjust the four parameter sliders to stress-test sovereign delivery timelines."
    )

    data_dir, using_demo = _resolve_data_dir()
    if using_demo:
        st.warning(
            "Production tables in data/processed/ are currently empty. "
            "Displaying the synthetic verification fixture strictly to test interface controls."
        )

    assumptions = load_assumptions(ASSUMPTIONS_PATH)
    inputs = _aggregate_country_inputs(data_dir, reference_year=int(assumptions["horizon_years"][0]))

    st.sidebar.header("Scenario Stress-Test Sliders")
    demand_mult = st.sidebar.slider("AI and Electrification Demand Multiplier", 0.70, 1.50, 1.00, 0.05)
    hw_mult = st.sidebar.slider("Transformer Lead-Time Multiplier", 0.70, 1.80, 1.00, 0.05)
    permit_mult = st.sidebar.slider("Regulatory Permitting Lag Multiplier", 0.70, 1.80, 1.00, 0.05)
    budget_mult = st.sidebar.slider("Budget Disbursement Multiplier", 0.50, 1.20, 1.00, 0.05)
    export_haircut = st.sidebar.slider("Export Control Copper Supply Haircut (%)", 0, 35, 0, 1) / 100.0

    weights = assumptions["index_weights"]
    bounds = assumptions["normalization_bounds"]
    eng = assumptions["engineering_defaults"]
    ctrl = assumptions["control_lag_parameters"]
    horizon_years = len(assumptions["horizon_years"])
    horizon_months = horizon_years * 12.0

    rows = []
    for _, row in inputs.iterrows():
        target_gw = float(row["announced_new_gw"]) * demand_mult
        adj_lpt_lead = float(row["transformer_lead_time_months"]) * hw_mult
        adj_permit = float(row["median_permitting_months"]) * permit_mult
        adj_budget = min(1.0, float(row["raw_budget_execution_ratio"]) * budget_mult)

        phys = compute_physical_requirements(
            announced_new_gw=target_gw,
            generation_mix_primary=str(row["generation_mix_primary"]),
            announced_transmission_km=float(row["announced_transmission_km"]),
            grid_loss_pct=float(row["grid_loss_pct"]),
            domestic_lpt_capacity_mva_yr=float(row["domestic_lpt_capacity_mva_yr"]),
            horizon_years=horizon_years,
            engineering_defaults=eng,
        )
        lag = compute_control_lag(
            median_permitting_months=adj_permit,
            transformer_lead_time_months=adj_lpt_lead,
            base_construction_months=float(eng["base_construction_months"]),
            court_injunction_active=bool(row["court_injunction_flag"]),
            raw_budget_execution_ratio=adj_budget,
            electricity_cpi_yoy_pct=float(row["electricity_cpi_yoy_pct"]),
            median_wage_growth_yoy_pct=float(row["median_wage_growth_yoy_pct"]),
            months_to_election=float(row["months_to_election"]),
            historical_freeze_count_10yr=int(row["historical_tariff_freeze_count_10yr"]),
            horizon_months=horizon_months,
            params=ctrl,
        )

        p_phys = round(
            0.45 * normalize_bounded(adj_lpt_lead, *bounds["transformer_lead_time_months"])
            + 0.30 * normalize_bounded(100.0 - float(row["historical_completion_rate_pct"]), *bounds["queue_non_completion_pct"])
            + 0.25 * normalize_bounded(phys.lpt_capacity_deficit_ratio, *bounds["lpt_capacity_deficit_ratio"]),
            2,
        )
        g_reg = round(
            min(100.0, normalize_bounded(adj_permit, *bounds["median_permitting_months"]) + (12.0 if int(row["export_control_flag"]) == 1 else 0.0)),
            2,
        )
        f_budget = normalize_bounded((1.0 - lag.effective_budget_execution_ratio) * 100.0, *bounds["budget_execution_shortfall_pct"])
        s_social = round(
            0.50 * normalize_bounded(float(row["annual_social_incidents"]), *bounds["social_disruption_incidents_yr"])
            + 0.30 * normalize_bounded(float(row["electricity_cpi_yoy_pct"]) - float(row["median_wage_growth_yoy_pct"]), *bounds["electricity_cpi_minus_wage_pct"])
            + 0.20 * (lag.tariff_freeze_probability * 100.0),
            2,
        )
        score = round(
            float(weights["P_phys"]) * p_phys
            + float(weights["G_reg"]) * g_reg
            + float(weights["F_budget"]) * f_budget
            + float(weights["S_social"]) * s_social,
            2,
        )
        realizable_gw = round(target_gw * lag.physically_realizable_share, 2)
        dom_cu = round(float(row["annual_copper_output_kt"]) * horizon_years * (1.0 - export_haircut), 2)

        rows.append(
            {
                "Country": row["country"],
                "Execution Lag Score": score,
                "P_phys": p_phys,
                "G_reg": g_reg,
                "F_budget": f_budget,
                "S_social": s_social,
                "Expected Delay (mo)": lag.expected_delay_beyond_base_months,
                "Target GW": round(target_gw, 2),
                "Realizable GW": realizable_gw,
                "Unmet GW Gap": round(target_gw - realizable_gw, 2),
                "Primary Copper Req (kt)": phys.net_primary_copper_required_kt,
                "Adjusted Copper Supply (kt)": dom_cu,
                "Net Copper Balance (kt)": round(dom_cu - phys.net_primary_copper_required_kt, 2),
            }
        )

    res_df = pd.DataFrame(rows).sort_values("Execution Lag Score", ascending=False)

    col1, col2, col3 = st.columns(3)
    col1.metric("Aggregate Target Grid Expansion", f"{res_df['Target GW'].sum():,.1f} GW")
    col2.metric("Aggregate Realizable Grid Capacity", f"{res_df['Realizable GW'].sum():,.1f} GW", delta=f"-{res_df['Unmet GW Gap'].sum():,.1f} GW gap", delta_color="inverse")
    col3.metric("Aggregate Primary Copper Balance", f"{res_df['Net Copper Balance (kt)'].sum():+,.0f} kt")

    fig = go.Figure()
    fig.add_trace(go.Bar(name="Target GW", x=res_df["Country"], y=res_df["Target GW"], marker_color="#D9E1E8"))
    fig.add_trace(go.Bar(name="Physically Realizable GW", x=res_df["Country"], y=res_df["Realizable GW"], marker_color="#1B365D"))
    fig.update_layout(barmode="group", title="Announced vs. Physically Realizable Grid Capacity (2026 to 2032)", yaxis_title="Gigawatts (GW)")
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Country Execution Lag Score and Physical Balance Table")
    st.dataframe(res_df, use_container_width=True, hide_index=True)

    st.download_button(
        label="Download Current Scenario Table (CSV)",
        data=res_df.to_csv(index=False).encode("utf-8"),
        file_name="scenario_stress_test_output.csv",
        mime="text/csv",
    )

    with st.expander("View Transparent Model Assumptions (assumptions.json)"):
        st.json(json.loads(ASSUMPTIONS_PATH.read_text(encoding="utf-8")))


if __name__ == "__main__":
    main()
