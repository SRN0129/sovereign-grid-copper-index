"""Master quantitative engine for the Sovereign Grid and Copper Execution Gap Index.

Connects all nine primary data tables from Steps 1 through 4 into one causal chain:
- Step 1: country_targets.csv + engineering_coefficients.csv
- Step 2: physical_grid_capacity.csv + equipment_trade_flows.csv + copper_supply_schedule.csv
- Step 3: policy_budget_audit.csv + regulatory_lag_log.csv
- Step 4: social_friction_events.csv + political_tariff_calendar.csv + historical_cycle_benchmarks.csv
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from models.control_lag import compute_control_lag
from models.physics import compute_physical_requirements


def normalize_bounded(value: float, low: float, high: float) -> float:
    """Linearly map a raw indicator onto [0.0, 100.0] using documented bounds."""
    if high <= low:
        raise ValueError(f"Invalid normalization bounds: [{low}, {high}]")
    clipped = min(max(float(value), low), high)
    return round(((clipped - low) / (high - low)) * 100.0, 2)


def load_assumptions(assumptions_path: Path) -> dict:
    """Load and validate model assumptions JSON."""
    with assumptions_path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)

    weights = data["index_weights"]
    total_w = sum(float(v) for v in weights.values())
    if not np.isclose(total_w, 1.0, atol=1e-6):
        raise ValueError(f"index_weights must sum to 1.0, got {total_w}")
    return data


def _sync_engineering_from_csv(processed_dir: Path, eng_defaults: dict) -> dict:
    """Overlay verified base estimates from Step 1 engineering_coefficients.csv if present."""
    eng = {
        **eng_defaults,
        "copper_tonnes_per_mw_generation": dict(eng_defaults["copper_tonnes_per_mw_generation"]),
    }
    coeff_path = processed_dir / "engineering_coefficients.csv"
    if not coeff_path.exists():
        return eng

    coeff_df = pd.read_csv(coeff_path)
    if coeff_df.empty:
        return eng

    lookup = dict(zip(coeff_df["parameter"], coeff_df["base_estimate"], strict=False))
    gen_map = {
        "solar": "copper_intensity_solar_pv",
        "wind_onshore": "copper_intensity_wind_onshore",
        "wind_offshore": "copper_intensity_wind_offshore",
        "nuclear": "copper_intensity_nuclear",
        "gas": "copper_intensity_natural_gas",
    }
    for key, param_name in gen_map.items():
        if param_name in lookup:
            eng["copper_tonnes_per_mw_generation"][key] = float(lookup[param_name])

    scalar_map = {
        "copper_tonnes_per_km_hv_transmission": "copper_intensity_hv_transmission",
        "copper_tonnes_per_mva_transformer": "copper_intensity_power_transformer",
        "mva_transformer_per_gw_expansion": "transformer_capacity_per_gw_expansion",
        "secondary_scrap_recovery_rate": "secondary_copper_scrap_share",
    }
    for eng_key, param_name in scalar_map.items():
        if param_name in lookup:
            eng[eng_key] = float(lookup[param_name])

    return eng


def compute_country_subscores(
    transformer_lead_months: float,
    completion_rate_pct: float,
    lpt_deficit_ratio: float,
    hardware_import_exposure_pct: float,
    median_permit_months: float,
    p90_permit_months: float,
    is_mineral_export_curb_risk: bool,
    effective_budget_ratio: float,
    utility_net_margin_pct: float,
    annual_social_incidents: float,
    stalled_asset_units: float,
    real_cpi_squeeze_pct: float,
    tariff_freeze_prob: float,
    bounds: dict,
    weights: dict,
) -> tuple[float, float, float, float, float]:
    """Compute the four 0-100 domain scores and weighted Execution Lag Score consistently."""
    # 1. Physical and hardware supply-chain score (P_phys)
    s_lpt_lead = normalize_bounded(transformer_lead_months, *bounds["transformer_lead_time_months"])
    s_non_comp = normalize_bounded(100.0 - completion_rate_pct, *bounds["queue_non_completion_pct"])
    s_lpt_def = normalize_bounded(lpt_deficit_ratio, *bounds["lpt_capacity_deficit_ratio"])
    hw_bounds = bounds.get("hardware_import_exposure_pct", [0.0, 70.0])
    s_hw_imp = normalize_bounded(hardware_import_exposure_pct, *hw_bounds)
    p_phys = round(0.35 * s_lpt_lead + 0.25 * s_non_comp + 0.20 * s_lpt_def + 0.20 * s_hw_imp, 2)

    # 2. Governance and permitting score (G_reg): combines median and P90 tail lag
    s_perm_med = normalize_bounded(median_permit_months, *bounds["median_permitting_months"])
    p90_bounds = bounds.get("p90_permitting_months", [12.0, 180.0])
    s_perm_p90 = normalize_bounded(p90_permit_months, *p90_bounds)
    # Sovereign mineral export halts/audits add regulatory uncertainty to resource-host grids/mines,
    # whereas outbound equipment export controls by net transformer exporters penalize foreign buyers.
    mineral_curb_penalty = 8.0 if is_mineral_export_curb_risk else 0.0
    g_reg = round(min(100.0, 0.70 * s_perm_med + 0.30 * s_perm_p90 + mineral_curb_penalty), 2)

    # 3. Fiscal and utility solvency score (F_budget): budget shortfall + utility margin distress
    shortfall_pct = (1.0 - effective_budget_ratio) * 100.0
    s_budg = normalize_bounded(shortfall_pct, *bounds["budget_execution_shortfall_pct"])
    margin_bounds = bounds.get("utility_margin_distress_pct", [-15.0, 5.0])
    # Lower or negative utility margin means higher distress: invert margin onto [0, 100]
    s_util_distress = round(100.0 - normalize_bounded(utility_net_margin_pct, *margin_bounds), 2)
    f_budget = round(0.75 * s_budg + 0.25 * s_util_distress, 2)

    # 4. Social opposition and electricity bill politics score (S_social)
    s_inc = normalize_bounded(annual_social_incidents, *bounds["social_disruption_incidents_yr"])
    s_stalled = normalize_bounded(stalled_asset_units, 0.0, 120.0)
    s_cpi = normalize_bounded(real_cpi_squeeze_pct, *bounds["electricity_cpi_minus_wage_pct"])
    s_social = round(
        0.40 * s_inc + 0.20 * s_stalled + 0.20 * s_cpi + 0.20 * (tariff_freeze_prob * 100.0), 2
    )

    composite = round(
        float(weights["P_phys"]) * p_phys
        + float(weights["G_reg"]) * g_reg
        + float(weights["F_budget"]) * f_budget
        + float(weights["S_social"]) * s_social,
        2,
    )
    return p_phys, g_reg, f_budget, s_social, composite


def _aggregate_country_inputs(processed_dir: Path, reference_year: int = 2026) -> pd.DataFrame:
    """Aggregate all structured CSV inputs into one verified table per country."""
    targets = pd.read_csv(processed_dir / "country_targets.csv")
    grid = pd.read_csv(processed_dir / "physical_grid_capacity.csv")
    copper = pd.read_csv(processed_dir / "copper_supply_schedule.csv")
    budgets = pd.read_csv(processed_dir / "policy_budget_audit.csv")
    regs = pd.read_csv(processed_dir / "regulatory_lag_log.csv")
    social = pd.read_csv(processed_dir / "social_friction_events.csv")
    politics = pd.read_csv(processed_dir / "political_tariff_calendar.csv")

    trade_path = processed_dir / "equipment_trade_flows.csv"
    trade = pd.read_csv(trade_path) if trade_path.exists() else pd.DataFrame()

    if targets.empty:
        raise ValueError("country_targets.csv is empty. Populate Step 1 data before running.")

    target_agg = (
        targets.groupby("country", as_index=False)
        .agg(
            announced_new_gw=("announced_new_gw", "sum"),
            announced_transmission_km=("announced_transmission_km", "sum"),
            announced_grid_budget_usd_bn=("announced_grid_budget_usd_bn", "sum"),
            generation_mix_primary=("generation_mix_primary", "first"),
        )
    )

    grid_agg = (
        grid.groupby("country", as_index=False)
        .agg(
            active_queue_gw=("active_queue_gw", "mean"),
            historical_completion_rate_pct=("historical_completion_rate_pct", "mean"),
            transformer_lead_time_months=("transformer_lead_time_months", "mean"),
            domestic_lpt_capacity_mva_yr=("domestic_lpt_capacity_mva_yr", "mean"),
            grid_loss_pct=("grid_loss_pct", "mean"),
        )
    )

    if not copper.empty:
        copper_agg = (
            copper.groupby("country", as_index=False)
            .agg(
                annual_copper_output_kt=("annual_copper_output_kt", "sum"),
                historical_mine_slippage_years=("historical_avg_slippage_years", "mean"),
            )
        )
    else:
        copper_agg = pd.DataFrame(
            columns=["country", "annual_copper_output_kt", "historical_mine_slippage_years"]
        )

    if not trade.empty and "hs_code" in trade.columns:
        hs8504 = trade[trade["hs_code"].astype(str) == "8504"].copy()
        if not hs8504.empty:
            # Net hardware exporters (such as China) have 0 import bottleneck exposure;
            # net importers face exposure driven by single-supplier share or net import deficit share.
            net_imp_share = np.where(
                hs8504["import_value_usd_mn"] > hs8504["export_value_usd_mn"],
                (hs8504["import_value_usd_mn"] - hs8504["export_value_usd_mn"])
                / np.maximum(1.0, hs8504["import_value_usd_mn"])
                * 100.0,
                0.0,
            )
            china_supplier_share = np.where(
                hs8504["top_partner_country"].astype(str).str.strip() == "China",
                hs8504["top_partner_share_pct"].astype(float),
                0.0,
            )
            hs8504["hardware_import_exposure_pct"] = np.where(
                (hs8504["export_value_usd_mn"] > hs8504["import_value_usd_mn"] * 2.0),
                0.0,
                np.maximum(net_imp_share, china_supplier_share),
            )
            hs8504["is_net_hardware_exporter"] = (
                hs8504["export_value_usd_mn"] > hs8504["import_value_usd_mn"] * 1.5
            ).astype(int)
            trade_agg = hs8504[
                ["country", "hardware_import_exposure_pct", "is_net_hardware_exporter"]
            ].drop_duplicates(subset=["country"])
        else:
            trade_agg = pd.DataFrame(
                columns=["country", "hardware_import_exposure_pct", "is_net_hardware_exporter"]
            )
    else:
        trade_agg = pd.DataFrame(
            columns=["country", "hardware_import_exposure_pct", "is_net_hardware_exporter"]
        )

    budgets = budgets.copy()
    budgets["exec_ratio"] = np.where(
        budgets["announced_grid_budget_usd_bn"] > 0,
        budgets["disbursed_capital_spend_usd_bn"] / budgets["announced_grid_budget_usd_bn"],
        1.0,
    )
    budget_agg = (
        budgets.groupby("country", as_index=False)
        .agg(
            raw_budget_execution_ratio=("exec_ratio", "mean"),
            state_utility_net_margin_pct=("state_utility_net_margin_pct", "mean"),
        )
    )

    reg_agg = (
        regs.groupby("country", as_index=False)
        .agg(
            median_permitting_months=("elapsed_months", "median"),
            p90_permitting_months=("elapsed_months", lambda s: float(np.percentile(s, 90))),
            export_control_flag=("export_control_flag", "max"),
        )
    )

    social_agg = (
        social.groupby("country", as_index=False)
        .agg(
            annual_social_incidents=("incident_count", "mean"),
            stalled_gw_or_kt=("stalled_gw_or_kt_copper", "sum"),
            court_injunction_flag=("court_injunction_flag", "max"),
        )
    )

    politics = politics.copy()
    politics["months_to_election"] = (
        (politics["next_national_election_year"] - reference_year) * 12.0
    ).clip(lower=0.0)
    pol_agg = politics[
        [
            "country",
            "months_to_election",
            "electricity_cpi_yoy_pct",
            "median_wage_growth_yoy_pct",
            "historical_tariff_freeze_count_10yr",
            "fiscal_deficit_gdp_pct",
        ]
    ].drop_duplicates(subset=["country"])

    merged = (
        target_agg.merge(grid_agg, on="country", how="left")
        .merge(copper_agg, on="country", how="left")
        .merge(trade_agg, on="country", how="left")
        .merge(budget_agg, on="country", how="left")
        .merge(reg_agg, on="country", how="left")
        .merge(social_agg, on="country", how="left")
        .merge(pol_agg, on="country", how="left")
    )

    merged["annual_copper_output_kt"] = merged["annual_copper_output_kt"].fillna(0.0)
    merged["historical_mine_slippage_years"] = merged["historical_mine_slippage_years"].fillna(0.0)
    merged["hardware_import_exposure_pct"] = merged["hardware_import_exposure_pct"].fillna(25.0)
    merged["is_net_hardware_exporter"] = merged["is_net_hardware_exporter"].fillna(0).astype(int)
    merged["export_control_flag"] = merged["export_control_flag"].fillna(0).astype(int)
    merged["court_injunction_flag"] = merged["court_injunction_flag"].fillna(0).astype(int)
    return merged


def _build_global_copper_balance(
    processed_dir: Path,
    eng: dict,
    horizon_years_list: list[int],
    tracked_grid_primary_cu_7yr_kt: float,
) -> pd.DataFrame:
    """Connect Step 4 historical_cycle_benchmarks.csv to compute the global 2026-2032 copper deficit."""
    hist_path = processed_dir / "historical_cycle_benchmarks.csv"
    if hist_path.exists():
        hist = pd.read_csv(hist_path)
        latest = hist.sort_values("year").iloc[-1] if not hist.empty else None
        constrained_mine_growth_pct = (
            float(latest["global_mine_supply_growth_pct"]) if latest is not None else 1.5
        )
        measured_lag_years = (
            float(latest["supply_response_lag_years"]) if latest is not None else 11.5
        )
    else:
        constrained_mine_growth_pct = 1.5
        measured_lag_years = 11.5

    base_mine_2026 = float(eng.get("global_2026_mined_copper_kt_yr", 23000.0))
    base_non_grid_2026 = float(
        eng.get("global_non_grid_and_maint_copper_2026_kt_yr", 20750.0)
    )
    non_grid_growth = float(eng.get("global_non_grid_demand_growth_pct_yr", 2.6)) / 100.0
    mine_growth = constrained_mine_growth_pct / 100.0

    # Rest-of-world power grids add ~32% on top of the 7 tracked economies (~68% of global grid build)
    annual_tracked_grid_cu = tracked_grid_primary_cu_7yr_kt / max(1, len(horizon_years_list))
    annual_row_grid_cu_2026 = annual_tracked_grid_cu * (0.32 / 0.68)

    rows = []
    for idx, yr in enumerate(horizon_years_list):
        mined_supply_kt = base_mine_2026 * ((1.0 + mine_growth) ** idx)
        non_grid_demand_kt = base_non_grid_2026 * ((1.0 + non_grid_growth) ** idx)
        # Grid demand ramps mildly across the 7-year build window while preserving the 7-year sum
        ramp = 0.88 + 0.04 * idx
        tracked_grid_kt = annual_tracked_grid_cu * ramp
        row_grid_kt = annual_row_grid_cu_2026 * ramp
        total_primary_demand_kt = non_grid_demand_kt + tracked_grid_kt + row_grid_kt
        balance_kt = mined_supply_kt - total_primary_demand_kt
        rows.append(
            {
                "year": int(yr),
                "constrained_mine_growth_pct": round(constrained_mine_growth_pct, 2),
                "historical_supply_lag_years": round(measured_lag_years, 1),
                "global_mined_copper_supply_kt": round(mined_supply_kt, 1),
                "non_grid_economy_demand_kt": round(non_grid_demand_kt, 1),
                "tracked_7country_grid_demand_kt": round(tracked_grid_kt, 1),
                "rest_of_world_grid_demand_kt": round(row_grid_kt, 1),
                "total_global_primary_demand_kt": round(total_primary_demand_kt, 1),
                "global_primary_copper_balance_kt": round(balance_kt, 1),
            }
        )
    return pd.DataFrame(rows)


def run_model(
    processed_dir: Path,
    assumptions_path: Path,
    output_dir: Path,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run the unified Execution Lag Score, scenario balance, and Monte Carlo engine."""
    assumptions = load_assumptions(assumptions_path)
    weights = assumptions["index_weights"]
    bounds = assumptions["normalization_bounds"]
    eng = _sync_engineering_from_csv(processed_dir, assumptions["engineering_defaults"])
    ctrl = assumptions["control_lag_parameters"]
    horizon_years_list = [int(y) for y in assumptions["horizon_years"]]
    horizon_years = len(horizon_years_list)
    horizon_months = horizon_years * 12.0
    reference_year = horizon_years_list[0]

    grid_cu_share = float(eng.get("grid_share_of_total_copper_supply", 0.28))
    slip_haircut_per_yr = float(eng.get("mine_slippage_annual_haircut_per_yr", 0.03))

    inputs = _aggregate_country_inputs(processed_dir, reference_year=reference_year)
    rng = np.random.default_rng(int(assumptions["monte_carlo"]["random_seed"]))
    n_trials = int(assumptions["monte_carlo"]["n_trials"])
    mc_cfg = assumptions["monte_carlo"]

    score_rows: list[dict] = []
    scenario_rows: list[dict] = []

    for _, row in inputs.iterrows():
        phys = compute_physical_requirements(
            announced_new_gw=float(row["announced_new_gw"]),
            generation_mix_primary=str(row["generation_mix_primary"]),
            announced_transmission_km=float(row["announced_transmission_km"]),
            grid_loss_pct=float(row["grid_loss_pct"]),
            domestic_lpt_capacity_mva_yr=float(row["domestic_lpt_capacity_mva_yr"]),
            horizon_years=horizon_years,
            engineering_defaults=eng,
        )

        lag = compute_control_lag(
            median_permitting_months=float(row["median_permitting_months"]),
            transformer_lead_time_months=float(row["transformer_lead_time_months"]),
            base_construction_months=float(eng["base_construction_months"]),
            court_injunction_active=bool(row["court_injunction_flag"]),
            raw_budget_execution_ratio=float(row["raw_budget_execution_ratio"]),
            electricity_cpi_yoy_pct=float(row["electricity_cpi_yoy_pct"]),
            median_wage_growth_yoy_pct=float(row["median_wage_growth_yoy_pct"]),
            months_to_election=float(row["months_to_election"]),
            historical_freeze_count_10yr=int(row["historical_tariff_freeze_count_10yr"]),
            horizon_months=horizon_months,
            params=ctrl,
        )

        is_mineral_curb = bool(int(row["export_control_flag"]) == 1 and int(row["is_net_hardware_exporter"]) == 0)
        real_cpi_squeeze = float(row["electricity_cpi_yoy_pct"]) - float(row["median_wage_growth_yoy_pct"])

        p_phys, g_reg, f_budget, s_social, composite = compute_country_subscores(
            transformer_lead_months=float(row["transformer_lead_time_months"]),
            completion_rate_pct=float(row["historical_completion_rate_pct"]),
            lpt_deficit_ratio=phys.lpt_capacity_deficit_ratio,
            hardware_import_exposure_pct=float(row["hardware_import_exposure_pct"]),
            median_permit_months=float(row["median_permitting_months"]),
            p90_permit_months=float(row["p90_permitting_months"]),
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

        # Slippage-adjusted 7-year mined copper and the 28% share historically available to power grids
        slippage_factor = max(
            0.65, 1.0 - slip_haircut_per_yr * float(row["historical_mine_slippage_years"])
        )
        raw_mined_7yr_kt = float(row["annual_copper_output_kt"]) * horizon_years
        slippage_adj_mined_7yr_kt = round(raw_mined_7yr_kt * slippage_factor, 2)
        grid_allocated_domestic_cu_kt = round(slippage_adj_mined_7yr_kt * grid_cu_share, 2)

        # Monte Carlo uncertainty across permitting, hardware, budget, AND demand_sigma_pct
        perm_draws = np.clip(
            rng.normal(
                float(row["median_permitting_months"]),
                float(row["median_permitting_months"]) * float(mc_cfg["permitting_sigma_pct"]),
                n_trials,
            ),
            6.0,
            180.0,
        )
        hw_draws = np.clip(
            rng.normal(
                float(row["transformer_lead_time_months"]),
                float(row["transformer_lead_time_months"]) * float(mc_cfg["hardware_sigma_pct"]),
                n_trials,
            ),
            6.0,
            96.0,
        )
        budget_draws = np.clip(
            rng.normal(
                lag.effective_budget_execution_ratio,
                lag.effective_budget_execution_ratio * float(mc_cfg["budget_sigma_pct"]),
                n_trials,
            ),
            0.15,
            1.0,
        )
        demand_draws = np.clip(
            rng.normal(1.0, float(mc_cfg["demand_sigma_pct"]), n_trials),
            0.75,
            1.30,
        )

        overlap = float(ctrl["hardware_overlap_factor"])
        lit_delay = (
            float(ctrl["court_injunction_expected_delay_months"])
            if bool(row["court_injunction_flag"])
            else 0.0
        )
        ideal_months = 12.0 + 12.0 * (1.0 - overlap) + float(eng["base_construction_months"])
        damping = float(ctrl.get("queuing_delay_damping", 0.50))
        pub_weight = float(ctrl.get("public_budget_share_weight", 0.50))
        total_draws = (
            perm_draws + hw_draws * (1.0 - overlap) + float(eng["base_construction_months"]) + lit_delay
        )
        delay_draws = np.maximum(0.0, total_draws - ideal_months)
        time_draws = ideal_months / (ideal_months + damping * delay_draws)
        fiscal_draws = (1.0 - pub_weight) + pub_weight * budget_draws
        realizable_share_draws = np.clip(time_draws * fiscal_draws, 0.15, 1.0)
        realizable_gw_draws = float(row["announced_new_gw"]) * realizable_share_draws
        copper_req_draws = phys.net_primary_copper_required_kt * demand_draws

        base_realizable_gw = round(float(row["announced_new_gw"]) * lag.physically_realizable_share, 2)

        score_rows.append(
            {
                "country": row["country"],
                "P_phys": p_phys,
                "G_reg": g_reg,
                "F_budget": f_budget,
                "S_social": s_social,
                "execution_lag_score": composite,
                "expected_delay_months": lag.expected_delay_beyond_base_months,
                "tariff_freeze_probability": lag.tariff_freeze_probability,
                "hardware_import_exposure_pct": round(float(row["hardware_import_exposure_pct"]), 1),
                "announced_new_gw": round(float(row["announced_new_gw"]), 2),
                "physically_realizable_gw_base": base_realizable_gw,
                "realizable_gw_p10": round(float(np.percentile(realizable_gw_draws, 10)), 2),
                "realizable_gw_p50": round(float(np.percentile(realizable_gw_draws, 50)), 2),
                "realizable_gw_p90": round(float(np.percentile(realizable_gw_draws, 90)), 2),
                "implied_copper_demand_kt": phys.total_copper_demand_kt,
                "net_primary_copper_required_kt": phys.net_primary_copper_required_kt,
                "primary_copper_p10_kt": round(float(np.percentile(copper_req_draws, 10)), 2),
                "primary_copper_p90_kt": round(float(np.percentile(copper_req_draws, 90)), 2),
                "lpt_capacity_deficit_ratio": phys.lpt_capacity_deficit_ratio,
                "domestic_copper_supply_horizon_kt": slippage_adj_mined_7yr_kt,
                "grid_allocated_copper_supply_kt": grid_allocated_domestic_cu_kt,
                "domestic_grid_copper_balance_kt": round(
                    grid_allocated_domestic_cu_kt - phys.net_primary_copper_required_kt, 2
                ),
            }
        )

        # Scenario table per country (enforces physical capacity ceiling: tighter delays never raise delivered GW)
        for scen_key, scen in assumptions["scenarios"].items():
            base_gw = float(row["announced_new_gw"])
            scen_demand_gw = base_gw * float(scen["demand_growth_multiplier"])
            scen_phys = compute_physical_requirements(
                announced_new_gw=scen_demand_gw,
                generation_mix_primary=str(row["generation_mix_primary"]),
                announced_transmission_km=float(row["announced_transmission_km"]),
                grid_loss_pct=float(row["grid_loss_pct"]),
                domestic_lpt_capacity_mva_yr=float(row["domestic_lpt_capacity_mva_yr"]),
                horizon_years=horizon_years,
                engineering_defaults=eng,
            )

            # When global export controls tighten, hardware-importing nations suffer an added LPT queue penalty
            trade_shock_mult = 1.0 + (
                float(scen["export_control_supply_haircut_pct"])
                * (float(row["hardware_import_exposure_pct"]) / 100.0)
            )
            scen_lag = compute_control_lag(
                median_permitting_months=float(row["median_permitting_months"])
                * float(scen["permitting_delay_multiplier"]),
                transformer_lead_time_months=float(row["transformer_lead_time_months"])
                * float(scen["hardware_lead_multiplier"])
                * trade_shock_mult,
                base_construction_months=float(eng["base_construction_months"]),
                court_injunction_active=bool(row["court_injunction_flag"]),
                raw_budget_execution_ratio=min(
                    1.0,
                    float(row["raw_budget_execution_ratio"])
                    * float(scen["budget_disbursement_multiplier"]),
                ),
                electricity_cpi_yoy_pct=float(row["electricity_cpi_yoy_pct"]),
                median_wage_growth_yoy_pct=float(row["median_wage_growth_yoy_pct"]),
                months_to_election=float(row["months_to_election"]),
                historical_freeze_count_10yr=int(row["historical_tariff_freeze_count_10yr"]),
                horizon_months=horizon_months,
                params=ctrl,
            )

            # Physical construction capacity is bounded by the baseline project pipeline (base_gw),
            # and cannot exceed target demand if demand falls (e.g. social/fiscal backlash).
            physical_build_ceiling_gw = base_gw * scen_lag.physically_realizable_share
            realized_gw = round(min(scen_demand_gw, physical_build_ceiling_gw), 2)
            unmet_gw = round(max(0.0, scen_demand_gw - realized_gw), 2)

            scen_grid_cu_supply = round(
                grid_allocated_domestic_cu_kt
                * (1.0 - float(scen["export_control_supply_haircut_pct"])),
                2,
            )
            net_cu_balance_kt = round(scen_grid_cu_supply - scen_phys.net_primary_copper_required_kt, 2)

            scenario_rows.append(
                {
                    "country": row["country"],
                    "scenario_key": scen_key,
                    "scenario_label": scen["label"],
                    "target_gw": round(scen_demand_gw, 2),
                    "realizable_gw": realized_gw,
                    "unmet_gw_gap": unmet_gw,
                    "expected_delay_months": scen_lag.expected_delay_beyond_base_months,
                    "primary_copper_required_kt": scen_phys.net_primary_copper_required_kt,
                    "adjusted_domestic_copper_supply_kt": scen_grid_cu_supply,
                    "net_copper_balance_kt": net_cu_balance_kt,
                }
            )

    scores_df = pd.DataFrame(score_rows).sort_values("execution_lag_score", ascending=False)
    scenarios_df = pd.DataFrame(scenario_rows)
    global_cu_df = _build_global_copper_balance(
        processed_dir=processed_dir,
        eng=eng,
        horizon_years_list=horizon_years_list,
        tracked_grid_primary_cu_7yr_kt=float(scores_df["net_primary_copper_required_kt"].sum()),
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    scores_df.to_csv(output_dir / "country_scores_2026_2032.csv", index=False)
    scenarios_df.to_csv(output_dir / "scenario_deficits.csv", index=False)
    global_cu_df.to_csv(output_dir / "global_copper_balance_2026_2032.csv", index=False)
    return scores_df, scenarios_df


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the Sovereign Grid and Copper Execution Gap Index."
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path("data/processed"),
        help="Directory containing processed CSV input tables.",
    )
    parser.add_argument(
        "--assumptions",
        type=Path,
        default=Path("models/assumptions.json"),
        help="Path to assumptions JSON configuration.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/processed"),
        help="Directory where computed output CSVs are written.",
    )
    args = parser.parse_args()
    scores_df, scenarios_df = run_model(args.data_dir, args.assumptions, args.output_dir)
    print(f"Computed scores for {len(scores_df)} countries and {len(scenarios_df)} scenario rows.")


if __name__ == "__main__":
    main()
