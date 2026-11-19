"""Generate institutional 300 DPI PNG and SVG charts from computed model outputs."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

NAVY = "#1B365D"
SLATE = "#5B7C99"
RUST = "#B5482A"
MUTED = "#D9E1E8"
DARK_TEXT = "#1F2933"


def _apply_clean_style(ax) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD2D9")
    ax.spines["bottom"].set_color("#CBD2D9")
    ax.grid(axis="x", linestyle="--", linewidth=0.6, alpha=0.5, color="#CBD2D9")
    ax.set_axisbelow(True)


def generate_all_charts(
    scores_csv: Path,
    scenarios_csv: Path,
    output_dir: Path,
    source_footer: str = "Source: Primary government registries, grid operators, USGS/IEA, author calculations.",
) -> list[Path]:
    """Generate clean institutional charts in PNG (300 DPI) and SVG formats."""
    scores = pd.read_csv(scores_csv).sort_values("execution_lag_score", ascending=True)
    scenarios = pd.read_csv(scenarios_csv)
    output_dir.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []

    # Chart 1: Announced vs. Physically Realizable GW (with Monte Carlo P10-P90 range)
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    y = np.arange(len(scores))
    height = 0.36
    ax.barh(y + height / 2, scores["announced_new_gw"], height, label="Announced Target (GW)", color=MUTED, edgecolor=NAVY)
    ax.barh(y - height / 2, scores["physically_realizable_gw_base"], height, label="Physically Realizable Base (GW)", color=NAVY)

    xerr_low = np.maximum(0.0, scores["physically_realizable_gw_base"] - scores["realizable_gw_p10"])
    xerr_high = np.maximum(0.0, scores["realizable_gw_p90"] - scores["physically_realizable_gw_base"])
    ax.errorbar(
        scores["physically_realizable_gw_base"],
        y - height / 2,
        xerr=[xerr_low, xerr_high],
        fmt="none",
        ecolor=RUST,
        elinewidth=1.4,
        capsize=3,
        label="Monte Carlo P10 to P90 Range",
    )
    ax.set_yticks(y)
    ax.set_yticklabels(scores["country"], color=DARK_TEXT, fontsize=10, fontweight="bold")
    ax.set_xlabel("Grid Expansion Capacity (GW, 2026 to 2032)", color=DARK_TEXT, fontsize=10)
    ax.set_title("Official Grid Targets vs. Physically Realizable Capacity (2026 to 2032)", color=NAVY, fontsize=12, fontweight="bold", loc="left", pad=12)
    ax.legend(frameon=False, loc="lower right", fontsize=8.5)
    _apply_clean_style(ax)
    fig.text(0.01, 0.01, source_footer, fontsize=7.5, color="#52606D")
    fig.tight_layout(rect=[0, 0.04, 1, 1])

    for ext in ("png", "svg"):
        p = output_dir / f"chart_01_announced_vs_realizable_gw.{ext}"
        fig.savefig(p, dpi=300)
        created.append(p)
    plt.close(fig)

    # Chart 2: Execution Lag Score Decomposition by Module
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    p_contrib = scores["P_phys"] * 0.30
    g_contrib = scores["G_reg"] * 0.30
    f_contrib = scores["F_budget"] * 0.20
    s_contrib = scores["S_social"] * 0.20

    ax.barh(y, p_contrib, color=NAVY, label="Physical and Electronics (30%)")
    ax.barh(y, g_contrib, left=p_contrib, color=SLATE, label="Regulatory Permitting (30%)")
    ax.barh(y, f_contrib, left=p_contrib + g_contrib, color="#9FB3C8", label="Fiscal Execution (20%)")
    ax.barh(y, s_contrib, left=p_contrib + g_contrib + f_contrib, color=RUST, label="Social and Tariff Risk (20%)")

    for idx, total in enumerate(scores["execution_lag_score"]):
        ax.text(total + 1.0, idx, f"{total:.1f}", va="center", fontsize=9, fontweight="bold", color=DARK_TEXT)

    ax.set_xlim(0, 108)
    ax.set_yticks(y)
    ax.set_yticklabels(scores["country"], color=DARK_TEXT, fontsize=10, fontweight="bold")
    ax.set_xlabel("Composite Execution Lag Score (0 = No Friction, 100 = Severe Constraint)", color=DARK_TEXT, fontsize=10)
    ax.set_title("Execution Lag Score Decomposition by Constraint Module", color=NAVY, fontsize=12, fontweight="bold", loc="left", pad=12)
    ax.legend(frameon=False, loc="lower right", fontsize=8.5)
    _apply_clean_style(ax)
    fig.text(0.01, 0.01, source_footer, fontsize=7.5, color="#52606D")
    fig.tight_layout(rect=[0, 0.04, 1, 1])

    for ext in ("png", "svg"):
        p = output_dir / f"chart_02_execution_lag_decomposition.{ext}"
        fig.savefig(p, dpi=300)
        created.append(p)
    plt.close(fig)

    # Chart 3: Scenario Comparison of Aggregate Unmet Grid Gap and Primary Copper Balance
    agg_scen = (
        scenarios.groupby(["scenario_key", "scenario_label"], as_index=False)
        .agg(
            total_unmet_gw=("unmet_gw_gap", "sum"),
            total_net_copper_kt=("net_copper_balance_kt", "sum"),
        )
    )
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.5, 4.2))
    labels = agg_scen["scenario_label"].tolist()
    x = np.arange(len(labels))

    ax1.bar(x, agg_scen["total_unmet_gw"], color=[SLATE, NAVY, RUST], width=0.55)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, rotation=12, ha="right", fontsize=8.5)
    ax1.set_ylabel("Unmet Grid Capacity (GW)", fontsize=9.5)
    ax1.set_title("Aggregate Unmet Grid Target", color=NAVY, fontsize=10.5, fontweight="bold")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    cu_colors = [RUST if v < 0 else NAVY for v in agg_scen["total_net_copper_kt"]]
    ax2.bar(x, agg_scen["total_net_copper_kt"], color=cu_colors, width=0.55)
    ax2.axhline(0, color=DARK_TEXT, linewidth=0.9)
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, rotation=12, ha="right", fontsize=8.5)
    ax2.set_ylabel("Net Primary Copper Balance (kt)", fontsize=9.5)
    ax2.set_title("Aggregate Primary Copper Balance", color=NAVY, fontsize=10.5, fontweight="bold")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.suptitle("Three-Scenario Physical Balance Stress Test (2026 to 2032)", color=NAVY, fontsize=12, fontweight="bold", y=0.98)
    fig.text(0.01, 0.01, source_footer, fontsize=7.5, color="#52606D")
    fig.tight_layout(rect=[0, 0.05, 1, 0.93])

    for ext in ("png", "svg"):
        p = output_dir / f"chart_03_scenario_balance.{ext}"
        fig.savefig(p, dpi=300)
        created.append(p)
    plt.close(fig)

    return created


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate institutional 300 DPI charts.")
    parser.add_argument("--scores", type=Path, default=Path("data/processed/country_scores_2026_2032.csv"))
    parser.add_argument("--scenarios", type=Path, default=Path("data/processed/scenario_deficits.csv"))
    parser.add_argument("--output-dir", type=Path, default=Path("outputs/charts"))
    args = parser.parse_args()
    paths = generate_all_charts(args.scores, args.scenarios, args.output_dir)
    print(f"Generated {len(paths)} chart files in {args.output_dir}")


if __name__ == "__main__":
    main()
