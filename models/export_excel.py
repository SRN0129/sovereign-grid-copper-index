"""Export a live-formula institutional Excel workbook for CIO and analyst audit.

Macro portfolio managers frequently audit models directly inside Excel. This script
generates models/execution_gap_model.xlsx with live Excel formulas referencing the
Assumptions sheet so weights and scenarios update automatically inside Excel.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import openpyxl
import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HEADER_FILL = PatternFill(start_color="1B365D", end_color="1B365D", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=10)
TITLE_FONT = Font(color="1B365D", bold=True, size=12)
SUBHEADER_FILL = PatternFill(start_color="EAF0F6", end_color="EAF0F6", fill_type="solid")


def _style_header_row(ws, row_idx: int, col_count: int) -> None:
    for col in range(1, col_count + 1):
        cell = ws.cell(row=row_idx, column=col)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _autosize_columns(ws) -> None:
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            val = "" if cell.value is None else str(cell.value)
            if val.startswith("="):
                max_len = max(max_len, 14)
            else:
                max_len = max(max_len, len(val))
        ws.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 42)


def export_live_excel(
    assumptions_path: Path,
    scores_csv: Path,
    scenarios_csv: Path,
    registry_csv: Path,
    output_xlsx: Path,
    triggers_csv: Path | None = None,
    sensitivity_csv: Path | None = None,
) -> Path:
    """Create a multi-tab Excel workbook with live formulas for Execution Lag Scores."""
    with assumptions_path.open("r", encoding="utf-8") as handle:
        assumptions = json.load(handle)

    scores_df = pd.read_csv(scores_csv)
    scenarios_df = pd.read_csv(scenarios_csv)
    registry_df = pd.read_csv(registry_csv) if registry_csv.exists() else pd.DataFrame()
    triggers_df = (
        pd.read_csv(triggers_csv)
        if triggers_csv is not None and triggers_csv.exists()
        else pd.DataFrame()
    )
    sens_df = (
        pd.read_csv(sensitivity_csv)
        if sensitivity_csv is not None and sensitivity_csv.exists()
        else pd.DataFrame()
    )

    wb = openpyxl.Workbook()

    # Tab 1: Assumptions (live driver cells)
    ws_assump = wb.active
    ws_assump.title = "Assumptions"
    ws_assump["A1"] = "Sovereign Grid and Copper Execution Gap Index: Model Assumptions"
    ws_assump["A1"].font = TITLE_FONT

    ws_assump["A3"] = "Parameter"
    ws_assump["B3"] = "Value"
    ws_assump["C3"] = "Notes"
    _style_header_row(ws_assump, 3, 3)

    weights = assumptions["index_weights"]
    rows_assump = [
        ("Weight_P_phys", float(weights["P_phys"]), "Physical hardware and copper lead-time weight"),
        ("Weight_G_reg", float(weights["G_reg"]), "Governance and permitting lag weight"),
        ("Weight_F_budget", float(weights["F_budget"]), "Fiscal and budget execution gap weight"),
        ("Weight_S_social", float(weights["S_social"]), "Social opposition and tariff risk weight"),
        ("Weight_Sum_Check", "=SUM(B4:B7)", "Must equal 1.00"),
        ("Horizon_Years", len(assumptions["horizon_years"]), "Analysis window length in years"),
        (
            "Scrap_Recovery_Rate",
            float(assumptions["engineering_defaults"]["secondary_scrap_recovery_rate"]),
            "Share of copper met via secondary scrap",
        ),
        (
            "MC_Trials",
            int(assumptions["monte_carlo"]["n_trials"]),
            "Monte Carlo simulation count",
        ),
    ]
    for idx, (param, val, note) in enumerate(rows_assump, start=4):
        ws_assump.cell(row=idx, column=1, value=param)
        ws_assump.cell(row=idx, column=2, value=val)
        ws_assump.cell(row=idx, column=3, value=note)
    _autosize_columns(ws_assump)

    # Tab 2: Execution_Lag_Score (uses live Excel formulas referencing Assumptions!B4:B7)
    ws_scores = wb.create_sheet("Execution_Lag_Score")
    headers_scores = [
        "Country",
        "P_phys (0-100)",
        "G_reg (0-100)",
        "F_budget (0-100)",
        "S_social (0-100)",
        "Execution_Lag_Score (Live Formula)",
        "Expected_Delay_Months",
        "Tariff_Freeze_Prob",
        "Announced_New_GW",
        "Realizable_GW_Base",
        "Unmet_GW_Gap (Live Formula)",
        "Realizable_GW_P10",
        "Realizable_GW_P50",
        "Realizable_GW_P90",
        "Primary_Copper_Required_kt",
        "Domestic_Copper_Supply_kt",
        "Net_Copper_Balance_kt (Live Formula)",
    ]
    for col_i, h in enumerate(headers_scores, start=1):
        ws_scores.cell(row=1, column=col_i, value=h)
    _style_header_row(ws_scores, 1, len(headers_scores))

    for r_idx, (_, rec) in enumerate(scores_df.iterrows(), start=2):
        ws_scores.cell(row=r_idx, column=1, value=rec["country"])
        ws_scores.cell(row=r_idx, column=2, value=float(rec["P_phys"]))
        ws_scores.cell(row=r_idx, column=3, value=float(rec["G_reg"]))
        ws_scores.cell(row=r_idx, column=4, value=float(rec["F_budget"]))
        ws_scores.cell(row=r_idx, column=5, value=float(rec["S_social"]))
        ws_scores.cell(
            row=r_idx,
            column=6,
            value=(
                f"=ROUND(B{r_idx}*Assumptions!$B$4 + C{r_idx}*Assumptions!$B$5 "
                f"+ D{r_idx}*Assumptions!$B$6 + E{r_idx}*Assumptions!$B$7, 2)"
            ),
        )
        ws_scores.cell(row=r_idx, column=7, value=float(rec["expected_delay_months"]))
        ws_scores.cell(row=r_idx, column=8, value=float(rec["tariff_freeze_probability"]))
        ws_scores.cell(row=r_idx, column=9, value=float(rec["announced_new_gw"]))
        ws_scores.cell(row=r_idx, column=10, value=float(rec["physically_realizable_gw_base"]))
        ws_scores.cell(row=r_idx, column=11, value=f"=ROUND(I{r_idx}-J{r_idx}, 2)")
        ws_scores.cell(row=r_idx, column=12, value=float(rec["realizable_gw_p10"]))
        ws_scores.cell(row=r_idx, column=13, value=float(rec["realizable_gw_p50"]))
        ws_scores.cell(row=r_idx, column=14, value=float(rec["realizable_gw_p90"]))
        ws_scores.cell(row=r_idx, column=15, value=float(rec["net_primary_copper_required_kt"]))
        ws_scores.cell(row=r_idx, column=16, value=float(rec["domestic_copper_supply_horizon_kt"]))
        ws_scores.cell(row=r_idx, column=17, value=f"=ROUND(P{r_idx}-O{r_idx}, 2)")

    # Total / average summary row with live formulas
    last_data_row = len(scores_df) + 1
    if last_data_row >= 2:
        tot_row = last_data_row + 1
        ws_scores.cell(row=tot_row, column=1, value="PORTFOLIO / SAMPLE TOTAL OR AVG")
        ws_scores.cell(row=tot_row, column=6, value=f"=ROUND(AVERAGE(F2:F{last_data_row}), 2)")
        ws_scores.cell(row=tot_row, column=9, value=f"=ROUND(SUM(I2:I{last_data_row}), 2)")
        ws_scores.cell(row=tot_row, column=10, value=f"=ROUND(SUM(J2:J{last_data_row}), 2)")
        ws_scores.cell(row=tot_row, column=11, value=f"=ROUND(SUM(K2:K{last_data_row}), 2)")
        ws_scores.cell(row=tot_row, column=15, value=f"=ROUND(SUM(O2:O{last_data_row}), 2)")
        ws_scores.cell(row=tot_row, column=16, value=f"=ROUND(SUM(P2:P{last_data_row}), 2)")
        ws_scores.cell(row=tot_row, column=17, value=f"=ROUND(SUM(Q2:Q{last_data_row}), 2)")
        for col_i in range(1, len(headers_scores) + 1):
            c = ws_scores.cell(row=tot_row, column=col_i)
            c.fill = SUBHEADER_FILL
            c.font = Font(bold=True)
    _autosize_columns(ws_scores)

    # Tab 3: Scenario_Deficits
    ws_scen = wb.create_sheet("Scenario_Deficits")
    for col_i, h in enumerate(scenarios_df.columns, start=1):
        ws_scen.cell(row=1, column=col_i, value=h)
    _style_header_row(ws_scen, 1, len(scenarios_df.columns))
    for r_idx, (_, rec) in enumerate(scenarios_df.iterrows(), start=2):
        for c_idx, col_name in enumerate(scenarios_df.columns, start=1):
            ws_scen.cell(row=r_idx, column=c_idx, value=rec[col_name])
    _autosize_columns(ws_scen)

    # Tab 4: Policy_Triggers_Watchlist (if provided)
    if not triggers_df.empty:
        ws_trig = wb.create_sheet("Policy_Triggers_Watchlist")
        for col_i, h in enumerate(triggers_df.columns, start=1):
            ws_trig.cell(row=1, column=col_i, value=h)
        _style_header_row(ws_trig, 1, len(triggers_df.columns))
        for r_idx, (_, rec) in enumerate(triggers_df.iterrows(), start=2):
            for c_idx, col_name in enumerate(triggers_df.columns, start=1):
                ws_trig.cell(row=r_idx, column=c_idx, value=rec[col_name])
        _autosize_columns(ws_trig)

    # Tab 5: Sensitivity_Audit (if provided)
    if not sens_df.empty:
        ws_sens = wb.create_sheet("Sensitivity_Audit")
        for col_i, h in enumerate(sens_df.columns, start=1):
            ws_sens.cell(row=1, column=col_i, value=h)
        _style_header_row(ws_sens, 1, len(sens_df.columns))
        for r_idx, (_, rec) in enumerate(sens_df.iterrows(), start=2):
            for c_idx, col_name in enumerate(sens_df.columns, start=1):
                ws_sens.cell(row=r_idx, column=c_idx, value=rec[col_name])
        _autosize_columns(ws_sens)

    # Tab 6: Sources_Registry
    ws_reg = wb.create_sheet("Sources_Registry")
    if not registry_df.empty:
        for col_i, h in enumerate(registry_df.columns, start=1):
            ws_reg.cell(row=1, column=col_i, value=h)
        _style_header_row(ws_reg, 1, len(registry_df.columns))
        for r_idx, (_, rec) in enumerate(registry_df.iterrows(), start=2):
            for c_idx, col_name in enumerate(registry_df.columns, start=1):
                ws_reg.cell(row=r_idx, column=c_idx, value=str(rec[col_name]))
    else:
        ws_reg["A1"] = "No sources logged yet. Populate data/sources_registry.csv."
    _autosize_columns(ws_reg)

    output_xlsx.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_xlsx)
    return output_xlsx


def main() -> None:
    parser = argparse.ArgumentParser(description="Export live-formula Excel model workbook.")
    parser.add_argument("--assumptions", type=Path, default=Path("models/assumptions.json"))
    parser.add_argument(
        "--scores", type=Path, default=Path("data/processed/country_scores_2026_2032.csv")
    )
    parser.add_argument(
        "--scenarios", type=Path, default=Path("data/processed/scenario_deficits.csv")
    )
    parser.add_argument("--registry", type=Path, default=Path("data/sources_registry.csv"))
    parser.add_argument(
        "--triggers", type=Path, default=Path("data/processed/policy_triggers_watchlist.csv")
    )
    parser.add_argument(
        "--sensitivity", type=Path, default=Path("data/processed/sensitivity_summary.csv")
    )
    parser.add_argument("--output", type=Path, default=Path("models/execution_gap_model.xlsx"))
    args = parser.parse_args()
    out = export_live_excel(
        args.assumptions,
        args.scores,
        args.scenarios,
        args.registry,
        args.output,
        triggers_csv=args.triggers,
        sensitivity_csv=args.sensitivity,
    )
    print(f"Exported live-formula Excel workbook to {out}")


if __name__ == "__main__":
    main()
