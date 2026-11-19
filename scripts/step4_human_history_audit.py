"""Step 4 Audit: Social Friction, Logistic Tariff-Freeze Risk, and 56-Year Historical Copper Lag."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from models.calculate_index import load_assumptions
from models.control_lag import logistic_tariff_freeze_probability


def main() -> None:
    assumptions = load_assumptions(ROOT / "models" / "assumptions.json")
    ctrl = assumptions["control_lag_parameters"]

    social = pd.read_csv(ROOT / "data" / "processed" / "social_friction_events.csv")
    pol = pd.read_csv(ROOT / "data" / "processed" / "political_tariff_calendar.csv")
    hist = pd.read_csv(ROOT / "data" / "processed" / "historical_cycle_benchmarks.csv")

    merged = social[["country", "incident_count", "stalled_gw_or_kt_copper", "court_injunction_flag"]].merge(
        pol, on="country"
    )
    rows = []
    for _, r in merged.iterrows():
        months_to_elec = max(0.0, (float(r["next_national_election_year"]) - 2026.0) * 12.0)
        p_freeze = logistic_tariff_freeze_probability(
            electricity_cpi_yoy_pct=float(r["electricity_cpi_yoy_pct"]),
            median_wage_growth_yoy_pct=float(r["median_wage_growth_yoy_pct"]),
            months_to_election=months_to_elec,
            historical_freeze_count_10yr=int(r["historical_tariff_freeze_count_10yr"]),
            params=ctrl,
        )
        rows.append(
            {
                "country": r["country"],
                "incidents_yr": int(r["incident_count"]),
                "court_flag": int(r["court_injunction_flag"]),
                "elec_cpi_pct": float(r["electricity_cpi_yoy_pct"]),
                "wage_pct": float(r["median_wage_growth_yoy_pct"]),
                "real_squeeze_pct": round(float(r["electricity_cpi_yoy_pct"]) - float(r["median_wage_growth_yoy_pct"]), 1),
                "freezes_10yr": int(r["historical_tariff_freeze_count_10yr"]),
                "next_elec": int(r["next_national_election_year"]),
                "freeze_prob_pct": round(p_freeze * 100.0, 1),
            }
        )

    out = pd.DataFrame(rows).sort_values("freeze_prob_pct", ascending=False)
    print("--- 7-COUNTRY SOCIAL FRICTION AND TARIFF-FREEZE PSYCHOLOGY MATRIX ---")
    print(out.to_string(index=False))

    print("\n--- 56-YEAR HISTORICAL COPPER SUPPLY-RESPONSE CYCLES (1970 TO 2026) ---")
    cycle_summary = (
        hist.groupby("cycle_name", as_index=False)
        .agg(
            years=("year", lambda s: f"{s.min()}-{s.max()}"),
            peak_real_usd_t=("real_copper_price_usd_tonne", "max"),
            min_mine_growth_pct=("global_mine_supply_growth_pct", "min"),
            max_lag_years=("supply_response_lag_years", "max"),
            peak_energy_cpi_pct=("cpi_energy_yoy_pct", "max"),
        )
    )
    print(cycle_summary.to_string(index=False))


if __name__ == "__main__":
    main()
