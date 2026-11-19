"""Step 1 Baseline Calculator: Convert 7-country official grid targets into raw physical copper and MVA requirements."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from models.calculate_index import load_assumptions
from models.physics import compute_physical_requirements


def main() -> None:
    assumptions = load_assumptions(ROOT / "models" / "assumptions.json")
    eng = assumptions["engineering_defaults"]
    horizon_years = len(assumptions["horizon_years"])
    targets = pd.read_csv(ROOT / "data" / "processed" / "country_targets.csv")

    rows = []
    for _, row in targets.iterrows():
        # Step 1 physical baseline uses neutral 7% reference grid loss until Step 2 country loss data is logged
        res = compute_physical_requirements(
            announced_new_gw=float(row["announced_new_gw"]),
            generation_mix_primary=str(row["generation_mix_primary"]),
            announced_transmission_km=float(row["announced_transmission_km"]),
            grid_loss_pct=7.0,
            domestic_lpt_capacity_mva_yr=0.0,
            horizon_years=horizon_years,
            engineering_defaults=eng,
        )
        rows.append(
            {
                "country": row["country"],
                "announced_new_gw": float(row["announced_new_gw"]),
                "announced_tx_km": float(row["announced_transmission_km"]),
                "announced_budget_usd_bn": float(row["announced_grid_budget_usd_bn"]),
                "required_transformer_gva": round(res.required_transformer_mva / 1000.0, 1),
                "total_copper_demand_kt": round(res.total_copper_demand_kt, 1),
                "net_primary_copper_kt": round(res.net_primary_copper_required_kt, 1),
            }
        )

    out_df = pd.DataFrame(rows).sort_values("total_copper_demand_kt", ascending=False)
    print(out_df.to_string(index=False))
    print("\n7-Country Totals (2026 to 2032):")
    print(f"  Announced New Capacity:   {out_df['announced_new_gw'].sum():,.1f} GW")
    print(f"  Announced Transmission:   {out_df['announced_tx_km'].sum():,.0f} km")
    print(f"  Announced Grid Budgets:   USD {out_df['announced_budget_usd_bn'].sum():,.1f} billion")
    print(f"  Required Transformers:    {out_df['required_transformer_gva'].sum():,.1f} GVA")
    print(f"  Implied Total Copper:     {out_df['total_copper_demand_kt'].sum():,.1f} kt")
    print(f"  Implied Primary Copper:   {out_df['net_primary_copper_kt'].sum():,.1f} kt")


if __name__ == "__main__":
    main()
