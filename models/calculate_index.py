"""Master quantitative engine for the Sovereign Grid and Copper Execution Gap Index.

Reads primary-sourced processed CSV datasets and models/assumptions.json, computes:
1. Four normalized sub-scores (P_phys, G_reg, F_budget, S_social) on a 0 to 100 scale
2. Composite Execution Lag Score (0 to 100)
3. Expected delivery delay (months) and physically realizable GW / copper demand
4. Three-scenario balance table and reproducible Monte Carlo sensitivity percentiles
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


def _aggregate_country_inputs(processed_dir: Path, reference_year: int = 2026) -> pd.DataFrame:
    """Aggregate the structured CSV inputs into one verified table per country."""
    targets = pd.read_csv(processed_dir / "country_targets.csv")
    grid = pd.read_csv(processed_dir / "physical_grid_capacity.csv")
    copper = pd.read_csv(processed_dir / "copper_supply_schedule.csv")
    budgets = pd.read_csv(processed_dir / "policy_budget_audit.csv")
    regs = pd.read_csv(processed_dir / "regulatory_lag_log.csv")
    social = pd.read_csv(processed_dir / "social_friction_events.csv")
    politics = pd.read_csv(processed_dir / "political_tariff_calendar.csv")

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
        .merge(budget_agg, on="country", how="left")
        .merge(reg_agg, on="country", how="left")
        .merge(social_agg, on="country", how="left")
        .merge(pol_agg, on="country", how="left")
    )

    merged["annual_copper_output_kt"] = merged["annual_copper_output_kt"].fillna(0.0)
    merged["historical_mine_slippage_years"] = merged["historical_mine_slippage_years"].fillna(0.0)
    merged["export_control_flag"] = merged["export_control_flag"].fillna(0).astype(int)
    merged["court_injunction_flag"] = merged["court_injunction_flag"].fillna(0).astype(int)
    return merged


def run_model(
    processed_dir: Path,
    assumptions_path: Path,
    output_dir: Path,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run the full Execution Lag Score, scenario balance, and Monte Carlo engine."""
    assumptions = load_assumptions(assumptions_path)
    weights = assumptions["index_weights"]
    bounds = assumptions["normalization_bounds"]
    eng = assumptions["engineering_defaults"]
    ctrl = assumptions["control_lag_parameters"]
    horizon_years = len(assumptions["horizon_years"])
    horizon_months = horizon_years * 12.0
    reference_year = int(assumptions["horizon_years"][0])

    inputs = _aggregate_country_inputs(processed_dir, reference_year=reference_year)
    rng = np.random.default_rng(int(assumptions["monte_carlo"]["random_seed"]))
    n_trials = int(assumptions["monte_carlo"]["n_trials"])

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

        # Module 1 sub-score: Physical and electronics capacity constraints
        s_lpt_lead = normalize_bounded(
            float(row["transformer_lead_time_months"]), *bounds["transformer_lead_time_months"]
        )
        s_non_comp = normalize_bounded(
            100.0 - float(row["historical_completion_rate_pct"]),
            *bounds["queue_non_completion_pct"],
        )
        s_lpt_def = normalize_bounded(
            phys.lpt_capacity_deficit_ratio, *bounds["lpt_capacity_deficit_ratio"]
        )
        p_phys = round(0.45 * s_lpt_lead + 0.30 * s_non_comp + 0.25 * s_lpt_def, 2)

        # Module 2 sub-score: Governance and regulatory lag
        s_perm = normalize_bounded(
            float(row["median_permitting_months"]), *bounds["median_permitting_months"]
        )
        export_penalty = 12.0 if int(row["export_control_flag"]) == 1 else 0.0
        g_reg = round(min(100.0, s_perm + export_penalty), 2)

        # Module 3 sub-score: Fiscal and budget execution shortfall
        shortfall_pct = (1.0 - lag.effective_budget_execution_ratio) * 100.0
        f_budget = normalize_bounded(shortfall_pct, *bounds["budget_execution_shortfall_pct"])

        # Module 4 sub-score: Social opposition and tariff politics
        s_inc = normalize_bounded(
            float(row["annual_social_incidents"]), *bounds["social_disruption_incidents_yr"]
        )
        real_cpi_squeeze = float(row["electricity_cpi_yoy_pct"]) - float(
            row["median_wage_growth_yoy_pct"]
        )
        s_cpi = normalize_bounded(real_cpi_squeeze, *bounds["electricity_cpi_minus_wage_pct"])
        s_social = round(0.50 * s_inc + 0.30 * s_cpi + 0.20 * (lag.tariff_freeze_probability * 100.0), 2)

        composite = round(
            float(weights["P_phys"]) * p_phys
            + float(weights["G_reg"]) * g_reg
            + float(weights["F_budget"]) * f_budget
            + float(weights["S_social"]) * s_social,
            2,
        )

        # Monte Carlo sensitivity on physically realizable GW over 2026 to 2032
        mc_cfg = assumptions["monte_carlo"]
        perm_draws = np.clip(
            rng.normal(
                float(row["median_permitting_months"]),
                float(row["median_permitting_months"]) * float(mc_cfg["permitting_sigma_pct"]),
                n_trials,
            ),
            6.0,
            120.0,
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
        overlap = float(ctrl["hardware_overlap_factor"])
        lit_delay = (
            float(ctrl["court_injunction_expected_delay_months"])
            if bool(row["court_injunction_flag"])
            else 0.0
        )
        ideal_months = 12.0 + 12.0 * (1.0 - overlap) + float(eng["base_construction_months"])
        damping = float(ctrl.get("queuing_delay_damping", 0.50))
        pub_weight = float(ctrl.get("public_budget_share_weight", 0.50))
        total_draws = perm_draws + hw_draws * (1.0 - overlap) + float(eng["base_construction_months"]) + lit_delay
        delay_draws = np.maximum(0.0, total_draws - ideal_months)
        time_draws = ideal_months / (ideal_months + damping * delay_draws)
        fiscal_draws = (1.0 - pub_weight) + pub_weight * budget_draws
        realizable_share_draws = np.clip(time_draws * fiscal_draws, 0.15, 1.0)
        realizable_gw_draws = float(row["announced_new_gw"]) * realizable_share_draws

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
                "announced_new_gw": round(float(row["announced_new_gw"]), 2),
                "physically_realizable_gw_base": round(
                    float(row["announced_new_gw"]) * lag.physically_realizable_share, 2
                ),
                "realizable_gw_p10": round(float(np.percentile(realizable_gw_draws, 10)), 2),
                "realizable_gw_p50": round(float(np.percentile(realizable_gw_draws, 50)), 2),
                "realizable_gw_p90": round(float(np.percentile(realizable_gw_draws, 90)), 2),
                "implied_copper_demand_kt": phys.total_copper_demand_kt,
                "net_primary_copper_required_kt": phys.net_primary_copper_required_kt,
                "lpt_capacity_deficit_ratio": phys.lpt_capacity_deficit_ratio,
                "domestic_copper_supply_horizon_kt": round(
                    float(row["annual_copper_output_kt"]) * horizon_years, 2
                ),
            }
        )

        # Scenario table per country
        for scen_key, scen in assumptions["scenarios"].items():
            scen_demand_gw = float(row["announced_new_gw"]) * float(scen["demand_growth_multiplier"])
            scen_phys = compute_physical_requirements(
                announced_new_gw=scen_demand_gw,
                generation_mix_primary=str(row["generation_mix_primary"]),
                announced_transmission_km=float(row["announced_transmission_km"]),
                grid_loss_pct=float(row["grid_loss_pct"]),
                domestic_lpt_capacity_mva_yr=float(row["domestic_lpt_capacity_mva_yr"]),
                horizon_years=horizon_years,
                engineering_defaults=eng,
            )
            scen_lag = compute_control_lag(
                median_permitting_months=float(row["median_permitting_months"])
                * float(scen["permitting_delay_multiplier"]),
                transformer_lead_time_months=float(row["transformer_lead_time_months"])
                * float(scen["hardware_lead_multiplier"]),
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

            realized_gw = round(scen_demand_gw * scen_lag.physically_realizable_share, 2)
            unmet_gw = round(max(0.0, scen_demand_gw - realized_gw), 2)
            domestic_cu_supply = (
                float(row["annual_copper_output_kt"])
                * horizon_years
                * (1.0 - float(scen["export_control_supply_haircut_pct"]))
            )
            net_cu_balance_kt = round(domestic_cu_supply - scen_phys.net_primary_copper_required_kt, 2)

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
                    "adjusted_domestic_copper_supply_kt": round(domestic_cu_supply, 2),
                    "net_copper_balance_kt": net_cu_balance_kt,
                }
            )

    scores_df = pd.DataFrame(score_rows).sort_values("execution_lag_score", ascending=False)
    scenarios_df = pd.DataFrame(scenario_rows)

    output_dir.mkdir(parents=True, exist_ok=True)
    scores_df.to_csv(output_dir / "country_scores_2026_2032.csv", index=False)
    scenarios_df.to_csv(output_dir / "scenario_deficits.csv", index=False)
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
