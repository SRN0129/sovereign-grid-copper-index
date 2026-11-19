"""Step 2 Physical Vulnerability Audit: Compare grid queues, transformer deficits, trade exposure, and copper conservation."""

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
    grid = pd.read_csv(ROOT / "data" / "processed" / "physical_grid_capacity.csv")
    trade = pd.read_csv(ROOT / "data" / "processed" / "equipment_trade_flows.csv")
    copper = pd.read_csv(ROOT / "data" / "processed" / "copper_supply_schedule.csv")

    cu_agg = (
        copper.groupby("country", as_index=False)
        .agg(
            primary_mine_kt_yr=("annual_copper_output_kt", "sum"),
            avg_slippage_yrs=("historical_avg_slippage_years", "mean"),
        )
    )
    hs8504 = trade[trade["hs_code"] == 8504][
        ["country", "import_value_usd_mn", "export_value_usd_mn", "top_partner_country", "top_partner_share_pct"]
    ].rename(
        columns={
            "import_value_usd_mn": "lpt_imp_usd_mn",
            "export_value_usd_mn": "lpt_exp_usd_mn",
            "top_partner_country": "lpt_top_partner",
            "top_partner_share_pct": "lpt_top_share_pct",
        }
    )

    merged = targets.merge(grid, on="country").merge(cu_agg, on="country").merge(hs8504, on="country")

    rows = []
    for _, r in merged.iterrows():
        phys = compute_physical_requirements(
            announced_new_gw=float(r["announced_new_gw"]),
            generation_mix_primary=str(r["generation_mix_primary"]),
            announced_transmission_km=float(r["announced_transmission_km"]),
            grid_loss_pct=float(r["grid_loss_pct"]),
            domestic_lpt_capacity_mva_yr=float(r["domestic_lpt_capacity_mva_yr"]),
            horizon_years=horizon_years,
            engineering_defaults=eng,
        )
        rows.append(
            {
                "country": r["country"],
                "queue_gw": float(r["active_queue_gw"]),
                "comp_pct": float(r["historical_completion_rate_pct"]),
                "lpt_lead_mo": float(r["transformer_lead_time_months"]),
                "lpt_def_pct": round(phys.lpt_capacity_deficit_ratio * 100.0, 1),
                "loss_pct": float(r["grid_loss_pct"]),
                "hs8504_top": f"{r['lpt_top_partner']} ({r['lpt_top_share_pct']:.0f}%)",
                "cu_mine_kt_yr": float(r["primary_mine_kt_yr"]),
                "cu_req_7yr_kt": round(phys.net_primary_copper_required_kt, 1),
            }
        )

    df = pd.DataFrame(rows).sort_values("lpt_lead_mo", ascending=False)
    print(df.to_string(index=False))
    print("\n7-Country Step 2 Physical Conservation Summary:")
    print(f"  Total Active Interconnection Queue: {df['queue_gw'].sum():,.1f} GW")
    print(f"  7-Country Primary Mined Copper/yr:  {df['cu_mine_kt_yr'].sum():,.0f} kt/yr (~61% of global mined copper)")
    print(f"  7-Year Grid Primary Copper Demand:  {df['cu_req_7yr_kt'].sum():,.1f} kt (using country-specific T&D losses)")
    hs8504_net = hs8504["lpt_exp_usd_mn"] - hs8504["lpt_imp_usd_mn"]
    print(f"  China HS 8504 Net Export Surplus:   USD +{float(hs8504.loc[hs8504['country']=='China','lpt_exp_usd_mn'].iloc[0] - hs8504.loc[hs8504['country']=='China','lpt_imp_usd_mn'].iloc[0]):,.0f}M")
    print(f"  US HS 8504 Net Import Deficit:      USD {float(hs8504.loc[hs8504['country']=='United States','lpt_exp_usd_mn'].iloc[0] - hs8504.loc[hs8504['country']=='United States','lpt_imp_usd_mn'].iloc[0]):,.0f}M")
    _ = hs8504_net


if __name__ == "__main__":
    main()
