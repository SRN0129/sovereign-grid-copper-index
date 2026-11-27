"""Interactive Streamlit simulator for the Sovereign Grid and Copper Execution Gap Index.

Uses the exact same scoring and physical functions as models/calculate_index.py so
interactive results and CLI/Excel results never diverge.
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
from plotly.subplots import make_subplots

from models.calculate_index import (
    _aggregate_country_inputs,
    _sync_engineering_from_csv,
    compute_country_subscores,
    load_assumptions,
)
from models.control_lag import compute_control_lag
from models.physics import compute_physical_requirements

st.set_page_config(
    page_title="Sovereign Grid and Copper Execution Gap Index",
    layout="wide",
)

ASSUMPTIONS_PATH = ROOT / "models" / "assumptions.json"
DEFAULT_DATA_DIR = ROOT / "data" / "processed"
FIXTURE_DATA_DIR = ROOT / "tests" / "fixtures" / "processed"
EXCEL_PATH = ROOT / "models" / "execution_gap_model.xlsx"
REGISTRY_PATH = ROOT / "data" / "sources_registry.csv"
DOSSIERS_MD = ROOT / "docs" / "country_political_anthropology_briefs.md"


def _resolve_data_dir() -> tuple[Path, bool]:
    targets = DEFAULT_DATA_DIR / "country_targets.csv"
    if targets.exists() and len(pd.read_csv(targets)) > 0:
        return DEFAULT_DATA_DIR, False
    return FIXTURE_DATA_DIR, True


def main() -> None:
    st.title("Sovereign Grid and Copper Execution Gap Index (2026 to 2032)")
    st.caption(
        "Plain-Language Physical, Hardware, Legal, Budget, and Political Constraint Simulator "
        "(India, United States, China, Germany, Chile, Peru, Democratic Republic of the Congo)"
    )

    data_dir, using_demo = _resolve_data_dir()
    if using_demo:
        st.warning("Using synthetic test fixtures because data/processed/ is empty.")

    assumptions = load_assumptions(ASSUMPTIONS_PATH)
    eng = _sync_engineering_from_csv(data_dir, assumptions["engineering_defaults"])
    inputs = _aggregate_country_inputs(data_dir, reference_year=int(assumptions["horizon_years"][0]))

    st.sidebar.header("Stress-Test Sliders")
    demand_mult = st.sidebar.slider("Electricity Demand Multiplier", 0.70, 1.50, 1.00, 0.05)
    hw_mult = st.sidebar.slider("Transformer Delivery Time Multiplier", 0.70, 1.80, 1.00, 0.05)
    permit_mult = st.sidebar.slider("Permitting Time Multiplier", 0.70, 1.80, 1.00, 0.05)
    budget_mult = st.sidebar.slider("Government Budget Spending Multiplier", 0.50, 1.20, 1.00, 0.05)
    export_haircut = st.sidebar.slider("Copper Export Restriction Cut (%)", 0, 35, 0, 1) / 100.0

    weights = assumptions["index_weights"]
    bounds = assumptions["normalization_bounds"]
    ctrl = assumptions["control_lag_parameters"]
    horizon_years = len(assumptions["horizon_years"])
    horizon_months = horizon_years * 12.0
    grid_cu_share = float(eng.get("grid_share_of_total_copper_supply", 0.28))
    slip_rate = float(eng.get("mine_slippage_annual_haircut_per_yr", 0.03))

    rows = []
    for _, row in inputs.iterrows():
        base_gw = float(row["announced_new_gw"])
        target_gw = base_gw * demand_mult
        trade_shock = 1.0 + export_haircut * (float(row["hardware_import_exposure_pct"]) / 100.0)
        adj_lpt_lead = float(row["transformer_lead_time_months"]) * hw_mult * trade_shock
        adj_permit_med = float(row["median_permitting_months"]) * permit_mult
        adj_permit_p90 = float(row["p90_permitting_months"]) * permit_mult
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
            median_permitting_months=adj_permit_med,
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

        is_mineral_curb = bool(
            int(row["export_control_flag"]) == 1 and int(row["is_net_hardware_exporter"]) == 0
        )
        real_cpi_squeeze = float(row["electricity_cpi_yoy_pct"]) - float(row["median_wage_growth_yoy_pct"])

        p_phys, g_reg, f_budget, s_social, score = compute_country_subscores(
            transformer_lead_months=adj_lpt_lead,
            completion_rate_pct=float(row["historical_completion_rate_pct"]),
            lpt_deficit_ratio=phys.lpt_capacity_deficit_ratio,
            hardware_import_exposure_pct=float(row["hardware_import_exposure_pct"]),
            median_permit_months=adj_permit_med,
            p90_permit_months=adj_permit_p90,
            is_mineral_export_curb_risk=is_mineral_curb,
            effective_budget_ratio=lag.effective_budget_execution_ratio,
            utility_net_margin_pct=float(row["state_utility_net_margin_pct"]),
            annual_social_incidents=float(row["annual_social_incidents"]),
            stalled_asset_units=float(row["stalled_gw_or_kt"]),
            real_cpi_squeeze_pct=real_cpi_squeeze,
            tariff_freeze_prob=lag.tariff_freeze_probability,
            bounds=bounds,
            weights=weights,
        )

        deliverable_gw = round(min(target_gw, base_gw * lag.physically_realizable_share), 2)
        slip_factor = max(0.65, 1.0 - slip_rate * float(row["historical_mine_slippage_years"]))
        grid_cu_supply = round(
            float(row["annual_copper_output_kt"])
            * horizon_years
            * slip_factor
            * grid_cu_share
            * (1.0 - export_haircut),
            2,
        )

        rows.append(
            {
                "Country": row["country"],
                "Constraint Score (0-100)": score,
                "Physical & Hardware": p_phys,
                "Permitting & Law": g_reg,
                "Budget & Utilities": f_budget,
                "Politics & Protests": s_social,
                "Added Delay (mo)": lag.expected_delay_beyond_base_months,
                "Promised GW": round(target_gw, 2),
                "Deliverable GW": deliverable_gw,
                "Share Deliverable (%)": round((deliverable_gw / target_gw) * 100.0, 1) if target_gw > 0 else 0.0,
                "Shortfall GW": round(max(0.0, target_gw - deliverable_gw), 2),
                "Grid Copper Needed (kt)": phys.net_primary_copper_required_kt,
                "Domestic Grid-Share Copper (kt)": grid_cu_supply,
                "Domestic Grid Copper Balance (kt)": round(grid_cu_supply - phys.net_primary_copper_required_kt, 2),
            }
        )

    res_df = pd.DataFrame(rows).sort_values("Constraint Score (0-100)", ascending=False)
    ex_china = res_df[res_df["Country"] != "China"]
    ex_shortfall_pct = (
        (ex_china["Shortfall GW"].sum() / ex_china["Promised GW"].sum()) * 100.0
        if not ex_china.empty and ex_china["Promised GW"].sum() > 0
        else 0.0
    )

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "1. Country Grid and Copper Simulator",
            "2. 56 Years of Copper History (1970 to 2026)",
            "3. Country Politics and Society Notes",
            "4. 21 Watchlist Events and Data Sources",
        ]
    )

    with tab1:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Promised New Power (7 Countries)", f"{res_df['Promised GW'].sum():,.1f} GW")
        c2.metric(
            "Physically Deliverable Power",
            f"{res_df['Deliverable GW'].sum():,.1f} GW",
            delta=f"-{res_df['Shortfall GW'].sum():,.1f} GW short",
            delta_color="inverse",
        )
        c3.metric("Shortfall Outside China", f"{ex_shortfall_pct:.1f}%")
        c4.metric("New Mined Copper Needed for Grids", f"{res_df['Grid Copper Needed (kt)'].sum():,.0f} kt")

        fig = go.Figure()
        fig.add_trace(
            go.Bar(
                name="Share of Target Deliverable (%)",
                x=res_df["Country"],
                y=res_df["Share Deliverable (%)"],
                marker_color="#1B365D",
            )
        )
        fig.add_trace(
            go.Bar(
                name="Overall Constraint Score (0 to 100)",
                x=res_df["Country"],
                y=res_df["Constraint Score (0-100)"],
                marker_color="#B5482A",
            )
        )
        fig.update_layout(
            barmode="group",
            title="Overall Constraint Score vs. Share of Promised Power Deliverable on Time",
            yaxis_title="Score or Percentage (%)",
        )
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Country Results Table")
        st.dataframe(res_df, use_container_width=True, hide_index=True)

        gcu_path = data_dir / "global_copper_balance_2026_2032.csv"
        if gcu_path.exists():
            st.subheader("Global Primary Copper Supply vs. Total Demand (2026 to 2032)")
            st.dataframe(pd.read_csv(gcu_path), use_container_width=True, hide_index=True)

        dl1, dl2 = st.columns(2)
        with dl1:
            st.download_button(
                label="Download Current Table (CSV)",
                data=res_df.to_csv(index=False).encode("utf-8"),
                file_name="scenario_stress_test_output.csv",
                mime="text/csv",
            )
        with dl2:
            if EXCEL_PATH.exists():
                st.download_button(
                    label="Download Audited Excel Workbook (.xlsx)",
                    data=EXCEL_PATH.read_bytes(),
                    file_name="execution_gap_model.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )

    with tab2:
        hist_path = data_dir / "historical_cycle_benchmarks.csv"
        if hist_path.exists():
            hist_df = pd.read_csv(hist_path).sort_values("year")
            fig_h = make_subplots(specs=[[{"secondary_y": True}]])
            fig_h.add_trace(
                go.Scatter(
                    x=hist_df["year"],
                    y=hist_df["real_copper_price_usd_tonne"],
                    name="Inflation-Adjusted Copper Price (2010 USD/t)",
                    mode="lines+markers",
                    line={"color": "#1B365D", "width": 3},
                ),
                secondary_y=False,
            )
            fig_h.add_trace(
                go.Scatter(
                    x=hist_df["year"],
                    y=hist_df["supply_response_lag_years"],
                    name="Time Needed for New Mines to Respond (Years)",
                    mode="lines+markers",
                    line={"color": "#B5482A", "width": 2.5, "dash": "dash"},
                ),
                secondary_y=True,
            )
            fig_h.update_layout(title="56 Years of Copper Prices vs. Mine Supply Delay (1970 to 2026)")
            fig_h.update_yaxes(title_text="Constant 2010 USD / tonne", secondary_y=False)
            fig_h.update_yaxes(title_text="Years of Supply Delay", secondary_y=True)
            st.plotly_chart(fig_h, use_container_width=True)
            st.dataframe(hist_df, use_container_width=True, hide_index=True)

    with tab3:
        if DOSSIERS_MD.exists():
            st.markdown(DOSSIERS_MD.read_text(encoding="utf-8"))

    with tab4:
        trig_path = data_dir / "policy_triggers_watchlist.csv"
        if trig_path.exists():
            trig_df = pd.read_csv(trig_path)
            sel_countries = st.multiselect(
                "Filter Watchlist Events by Country",
                options=sorted(trig_df["country"].unique().tolist()),
                default=sorted(trig_df["country"].unique().tolist()),
            )
            st.dataframe(
                trig_df[trig_df["country"].isin(sel_countries)],
                use_container_width=True,
                hide_index=True,
            )
        if REGISTRY_PATH.exists():
            st.subheader("Verified Primary Data Sources (SHA-256)")
            st.dataframe(pd.read_csv(REGISTRY_PATH), use_container_width=True, hide_index=True)
        with st.expander("View All Model Assumptions (assumptions.json)"):
            st.json(json.loads(ASSUMPTIONS_PATH.read_text(encoding="utf-8")))


if __name__ == "__main__":
    main()
