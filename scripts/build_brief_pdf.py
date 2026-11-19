"""Build the minimalist 1-page institutional Executive Macro Brief PDF (<1 MB)."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

NAVY = colors.HexColor("#1B365D")
RUST = colors.HexColor("#B5482A")
LIGHT_BG = colors.HexColor("#F4F7FA")
DARK_TEXT = colors.HexColor("#1F2933")
MUTED_TEXT = colors.HexColor("#52606D")


def build_executive_brief(
    scores_csv: Path,
    triggers_csv: Path,
    chart_png: Path,
    output_pdf: Path,
    report_subtitle: str = "Physical, Regulatory, Fiscal, and Social Constraints on Sovereign Electrification (2026 to 2032)",
    repo_url: str = "https://github.com/SRN0129/sovereign-grid-copper-index",
) -> Path:
    """Compile a crisp 1-page PDF executive brief suitable for direct CIO email outreach."""
    scores = pd.read_csv(scores_csv).sort_values("execution_lag_score", ascending=False)
    triggers = pd.read_csv(triggers_csv) if triggers_csv.exists() else pd.DataFrame()

    output_pdf.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(output_pdf),
        pagesize=LETTER,
        leftMargin=0.55 * inch,
        rightMargin=0.55 * inch,
        topMargin=0.45 * inch,
        bottomMargin=0.40 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "BriefTitle", parent=styles["Heading1"], fontSize=14, leading=17, textColor=NAVY, spaceAfter=2
    )
    sub_style = ParagraphStyle(
        "BriefSub", parent=styles["Normal"], fontSize=8.5, leading=11, textColor=MUTED_TEXT, spaceAfter=8
    )
    section_style = ParagraphStyle(
        "SectionHdr", parent=styles["Heading2"], fontSize=10, leading=12, textColor=NAVY, spaceBefore=6, spaceAfter=4
    )
    body_style = ParagraphStyle(
        "Body", parent=styles["Normal"], fontSize=8.5, leading=11.5, textColor=DARK_TEXT, spaceAfter=3
    )
    footer_style = ParagraphStyle(
        "Footer", parent=styles["Normal"], fontSize=7.2, leading=9.5, textColor=MUTED_TEXT
    )

    story = []
    story.append(Paragraph("SOVEREIGN GRID AND COPPER EXECUTION GAP INDEX: EXECUTIVE MACRO BRIEF", title_style))
    story.append(Paragraph(report_subtitle, sub_style))

    # Top 3 auto-derived quantitative findings
    top_constrained = scores.iloc[0]
    total_announced = float(scores["announced_new_gw"].sum())
    total_realizable = float(scores["physically_realizable_gw_base"].sum())
    gap_pct = (1.0 - total_realizable / total_announced) * 100.0 if total_announced > 0 else 0.0
    total_cu_req = float(scores["net_primary_copper_required_kt"].sum())
    total_cu_sup = float(scores["domestic_copper_supply_horizon_kt"].sum())
    net_cu_bal = total_cu_sup - total_cu_req

    story.append(Paragraph("1. Core Empirical Findings", section_style))
    findings = [
        (
            f"<b>Aggregate Grid Shortfall:</b> Across the {len(scores)} tracked economies, "
            f"official announcements target <b>{total_announced:,.1f} GW</b> of new grid capacity "
            f"(2026 to 2032), while physical, permitting, and budget limits allow an estimated "
            f"<b>{total_realizable:,.1f} GW</b> (an execution shortfall of <b>{gap_pct:.1f}%</b>)."
        ),
        (
            f"<b>Highest Sovereign Constraint:</b> <b>{top_constrained['country']}</b> records the "
            f"highest Execution Lag Score (<b>{top_constrained['execution_lag_score']:.1f}/100</b>), "
            f"with an expected delivery delay of <b>{top_constrained['expected_delay_months']:.1f} months</b> "
            f"beyond baseline and an estimated pre-election tariff freeze probability of "
            f"<b>{top_constrained['tariff_freeze_probability']*100:.1f}%</b>."
        ),
        (
            f"<b>Primary Copper Mass Balance:</b> Implied net primary copper demand across tracked "
            f"grid targets totals <b>{total_cu_req:,.0f} kt</b> against <b>{total_cu_sup:,.0f} kt</b> "
            f"of domestic tracked supply (aggregate balance: <b>{net_cu_bal:+,.0f} kt</b> before global trade clearing)."
        ),
    ]
    for f_text in findings:
        story.append(Paragraph(f_text, body_style))

    # Summary Chart
    if chart_png.exists():
        story.append(Spacer(1, 4))
        img = Image(str(chart_png), width=7.2 * inch, height=3.35 * inch, kind="proportional")
        story.append(img)
        story.append(Spacer(1, 4))

    # Policy Triggers Table (Top 5 rows)
    story.append(Paragraph("2. Observable 12-Month Policy Triggers (Falsification Watchlist)", section_style))
    table_data = [["Country", "Observable Event", "Window", "Impact if Triggered"]]
    if not triggers.empty:
        for _, row in triggers.head(5).iterrows():
            table_data.append(
                [
                    str(row["country"]),
                    Paragraph(str(row["observable_event"]), body_style),
                    str(row["expected_decision_window"]),
                    f"{row['direction_if_triggered']} ({row['lag_score_impact_points']} pts)",
                ]
            )
    else:
        table_data.append(["Pending", "Populate data/processed/policy_triggers_watchlist.csv", "2026 to 2027", "TBD"])

    tbl = Table(table_data, colWidths=[1.05 * inch, 3.65 * inch, 1.15 * inch, 1.45 * inch])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD2D9")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.append(tbl)
    story.append(Spacer(1, 8))

    story.append(
        Paragraph(
            f"<b>Audit Trail and Interactive Model:</b> All primary documents are SHA-256 hashed in "
            f"sources_registry.csv. Full code, live-formula Excel workbook, and interactive scenario tool: {repo_url}",
            footer_style,
        )
    )

    doc.build(story)
    return output_pdf


def main() -> None:
    parser = argparse.ArgumentParser(description="Build 1-page Executive Macro Brief PDF.")
    parser.add_argument("--scores", type=Path, default=Path("data/processed/country_scores_2026_2032.csv"))
    parser.add_argument("--triggers", type=Path, default=Path("data/processed/policy_triggers_watchlist.csv"))
    parser.add_argument(
        "--chart", type=Path, default=Path("outputs/charts/chart_01_announced_vs_realizable_gw.png")
    )
    parser.add_argument(
        "--output", type=Path, default=Path("outputs/reports/Executive_Macro_Brief_1Page.pdf")
    )
    args = parser.parse_args()
    out = build_executive_brief(args.scores, args.triggers, args.chart, args.output)
    size_kb = out.stat().st_size / 1024.0
    print(f"Built 1-page Executive Brief at {out} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
