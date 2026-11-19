"""Step 3 Governance, Budget Execution, and Regulatory Permitting Audit Summary."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> None:
    budgets = pd.read_csv(ROOT / "data" / "processed" / "policy_budget_audit.csv")
    regs = pd.read_csv(ROOT / "data" / "processed" / "regulatory_lag_log.csv")

    budgets["budget_exec_pct"] = (
        budgets["disbursed_capital_spend_usd_bn"] / budgets["announced_grid_budget_usd_bn"] * 100.0
    ).round(1)

    reg_summary = (
        regs.groupby("country", as_index=False)
        .agg(
            logged_projects=("project_name", "count"),
            median_permit_mo=("elapsed_months", "median"),
            p90_permit_mo=("elapsed_months", lambda s: round(float(np.percentile(s, 90)), 1)),
            max_permit_mo=("elapsed_months", "max"),
            export_ctrl=("export_control_flag", "max"),
        )
    )

    merged = budgets[
        [
            "country",
            "budget_exec_pct",
            "state_utility_net_margin_pct",
            "tariff_subsidy_burden_gdp_pct",
        ]
    ].merge(reg_summary, on="country")

    merged = merged.sort_values("median_permit_mo", ascending=False)
    print(merged.to_string(index=False))
    print("\nStep 3 Governance Summary:")
    print(f"  Total Audited Named Infrastructure and Mining Projects: {len(regs)}")
    print(f"  Cross-Country Median Permitting Lag Range: {merged['median_permit_mo'].min():.0f} mo (China) to {merged['median_permit_mo'].max():.0f} mo ({merged.iloc[0]['country']})")
    print(f"  Budget Execution Ratio Range: {merged['budget_exec_pct'].min():.1f}% (DRC) to {merged['budget_exec_pct'].max():.1f}% (China)")
    export_ctrl_countries = merged.loc[merged["export_ctrl"] == 1, "country"].tolist()
    print(f"  Active Mineral/Equipment Export Controls: {', '.join(export_ctrl_countries)}")


if __name__ == "__main__":
    main()
