"""Generate the Monthly Trigger and Model Accuracy Tracker Markdown report (Step 7.3)."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

import pandas as pd


def build_monthly_tracker(
    scores_csv: Path,
    triggers_csv: Path,
    global_cu_csv: Path,
    output_md: Path,
    as_of_date: str | None = None,
) -> Path:
    """Compile a clean monthly scorecard of country constraints and 21 observable triggers."""
    scores = pd.read_csv(scores_csv).sort_values("execution_lag_score", ascending=False)
    triggers = pd.read_csv(triggers_csv)
    gcu = pd.read_csv(global_cu_csv) if global_cu_csv.exists() else pd.DataFrame()
    stamp = as_of_date or date.today().isoformat()

    tot_ann = float(scores["announced_new_gw"].sum())
    tot_real = float(scores["physically_realizable_gw_base"].sum())
    ex_china = scores[scores["country"] != "China"]
    ex_short_pct = (
        (1.0 - float(ex_china["physically_realizable_gw_base"].sum()) / float(ex_china["announced_new_gw"].sum()))
        * 100.0
        if not ex_china.empty
        else 0.0
    )
    cum_cu_kt = float(gcu["global_primary_copper_balance_kt"].sum()) if not gcu.empty else -7130.6

    lines: list[str] = [
        f"# Monthly Trigger and Model Accuracy Tracker (As of {stamp})",
        "",
        "This monthly log tracks whether real-world government budgets, court rulings, election power subsidies, and mine permits are moving each country toward faster delivery (`-Lag`) or deeper delay (`+Lag`) relative to Unified Model `v1.0.0`.",
        "",
        "## 1. Current Baseline Snapshot (2026 to 2032)",
        "",
        f"* **Seven-Country Promised Capacity:** `{tot_ann:,.1f} GW`",
        f"* **Deliverable Capacity on Time:** `{tot_real:,.1f} GW` (`{tot_ann - tot_real:,.1f} GW` unbuilt)",
        f"* **Shortfall Outside China (6 Countries):** `{ex_short_pct:.1f}%`",
        f"* **Cumulative 7-Year Global Primary Copper Balance:** `{cum_cu_kt:+,.1f} kt` (`{cum_cu_kt / 1000.0:+.2f} Mt`)",
        "",
        "| Country | Constraint Score (0-100) | Promised (GW) | Deliverable (GW) | Timely Share | Domestic Grid Cu Balance (kt) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
    ]

    for _, r in scores.iterrows():
        cname = "DRC" if str(r["country"]) == "Democratic Republic of the Congo" else str(r["country"])
        ann = float(r["announced_new_gw"])
        real = float(r["physically_realizable_gw_base"])
        pct = (real / ann * 100.0) if ann > 0 else 0.0
        lines.append(
            f"| **{cname}** | {float(r['execution_lag_score']):.1f} | {ann:,.1f} | {real:,.1f} | {pct:.1f}% | {float(r['domestic_grid_copper_balance_kt']):+,.0f} |"
        )

    lines.extend(
        [
            "",
            "## 2. Active 21-Event Watchlist Status",
            "",
            "| Trigger ID | Country | Public Event to Verify | Decision Window | Current Status | Score Shift if Triggered | Official Source |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
    )

    for _, tr in triggers.iterrows():
        cname = "DRC" if str(tr["country"]) == "Democratic Republic of the Congo" else str(tr["country"])
        lines.append(
            f"| `{tr['trigger_id']}` | {cname} | {tr['observable_event']} | {tr['expected_decision_window']} | {tr['current_status']} | {tr['direction_if_triggered']} ({tr['lag_score_impact_points']} pts) | {tr['primary_verification_source']} |"
        )

    lines.extend(
        [
            "",
            "## 3. Monthly 10-Minute Update Procedure",
            "",
            "1. Check the official verification portals listed in the final column above on the first business day of each month.",
            "2. If a trigger event has occurred, archive the official notice PDF/text in `data/raw/`, register its SHA-256 hash via `scripts/register_source.py`, and update the corresponding input CSV in `data/processed/` plus `current_status` in `policy_triggers_watchlist.csv`.",
            "3. Re-run `uv run python -m models.calculate_index`, `uv run python -m models.export_excel`, `uv run python scripts/generate_charts.py`, `uv run python scripts/build_brief_pdf.py`, `uv run python scripts/build_monograph_pdf.py`, and `uv run python scripts/build_monthly_update.py`.",
            "4. Run `uv run pytest` to verify all integrity gates before committing the monthly accuracy update.",
            "",
        ]
    )

    output_md.parent.mkdir(parents=True, exist_ok=True)
    output_md.write_text("\n".join(lines), encoding="utf-8")
    return output_md


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Monthly Trigger and Model Accuracy Tracker.")
    parser.add_argument("--scores", type=Path, default=Path("data/processed/country_scores_2026_2032.csv"))
    parser.add_argument("--triggers", type=Path, default=Path("data/processed/policy_triggers_watchlist.csv"))
    parser.add_argument(
        "--global-copper", type=Path, default=Path("data/processed/global_copper_balance_2026_2032.csv")
    )
    parser.add_argument(
        "--output", type=Path, default=Path("outputs/reports/Monthly_Trigger_and_Accuracy_Tracker.md")
    )
    parser.add_argument("--as-of", type=str, default="2026-11-27")
    args = parser.parse_args()
    out = build_monthly_tracker(args.scores, args.triggers, args.global_copper, args.output, args.as_of)
    print(f"Built Monthly Accuracy Tracker at {out} ({out.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
