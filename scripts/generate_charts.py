"""Generate institutional 300 DPI PNG and SVG charts from computed model outputs."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

NAVY = "#1B365D"
SLATE = "#5B7C99"
RUST = "#B5482A"
GOLD = "#C58B2A"
MUTED = "#D9E1E8"
DARK_TEXT = "#1F2933"
GRAY_TEXT = "#52606D"


def _apply_clean_style(ax, grid_axis: str = "x") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD2D9")
    ax.spines["bottom"].set_color("#CBD2D9")
    ax.grid(axis=grid_axis, linestyle="--", linewidth=0.6, alpha=0.5, color="#CBD2D9")
    ax.set_axisbelow(True)


def _short_country(name: str) -> str:
    return "DRC" if name == "Democratic Republic of the Congo" else name


def generate_all_charts(
    scores_csv: Path,
    scenarios_csv: Path,
    output_dir: Path,
    data_dir: Path | None = None,
    source_footer: str = "Source: Primary government registries, grid operators, IEA, USGS, UN Comtrade/OEC, author calculations.",
) -> list[Path]:
    """Generate 3 core charts plus 3 extended physical/historical charts (PNG 300 DPI + SVG)."""
    scores = pd.read_csv(scores_csv).copy()
    scores["short_country"] = scores["country"].map(_short_country)
    scores["realization_pct"] = (
        scores["physically_realizable_gw_base"] / scores["announced_new_gw"] * 100.0
    ).round(1)
    scenarios = pd.read_csv(scenarios_csv).copy()
    output_dir.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []

    # ------------------------------------------------------------------
    # Chart 1: Two-panel Announced vs Realizable GW + Realization Rate (%)
    # ------------------------------------------------------------------
    scores_by_gw = scores.sort_values("announced_new_gw", ascending=True)
    major = scores_by_gw.tail(min(4, len(scores_by_gw)))
    scores_by_rate = scores.sort_values("realization_pct", ascending=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.6), gridspec_kw={"width_ratios": [1.15, 1.0]})

    y1 = np.arange(len(major))
    h = 0.36
    ax1.barh(
        y1 + h / 2,
        major["announced_new_gw"],
        h,
        label="Announced Target (GW)",
        color=MUTED,
        edgecolor=NAVY,
    )
    ax1.barh(
        y1 - h / 2,
        major["physically_realizable_gw_base"],
        h,
        label="Realizable Base (GW)",
        color=NAVY,
    )
    xerr_low = np.maximum(0.0, major["physically_realizable_gw_base"] - major["realizable_gw_p10"])
    xerr_high = np.maximum(0.0, major["realizable_gw_p90"] - major["physically_realizable_gw_base"])
    ax1.errorbar(
        major["physically_realizable_gw_base"],
        y1 - h / 2,
        xerr=[xerr_low, xerr_high],
        fmt="none",
        ecolor=RUST,
        elinewidth=1.4,
        capsize=3,
        label="Monte Carlo P10 to P90",
    )
    ax1.set_yticks(y1)
    ax1.set_yticklabels(major["short_country"], color=DARK_TEXT, fontsize=9.5, fontweight="bold")
    ax1.set_xlabel("Grid Expansion (GW, 2026 to 2032)", color=DARK_TEXT, fontsize=9)
    ax1.set_title("A. Major Demand Poles: Announced vs. Realizable", color=NAVY, fontsize=10.5, fontweight="bold", loc="left")
    ax1.legend(frameon=False, loc="lower right", fontsize=8)
    _apply_clean_style(ax1)

    y2 = np.arange(len(scores_by_rate))
    bar_colors = [NAVY if c == "China" else (SLATE if r >= 50 else RUST) for c, r in zip(scores_by_rate["short_country"], scores_by_rate["realization_pct"], strict=False)]
    ax2.barh(y2, scores_by_rate["realization_pct"], color=bar_colors, height=0.58)
    for idx, pct in enumerate(scores_by_rate["realization_pct"]):
        ax2.text(
            pct + 1.8,
            idx,
            f"{pct:.1f}%",
            va="center",
            fontsize=8.5,
            fontweight="bold",
            color=DARK_TEXT,
            bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.8},
        )
    ex_china = scores[scores["country"] != "China"]
    if not ex_china.empty and ex_china["announced_new_gw"].sum() > 0:
        ex_rate = ex_china["physically_realizable_gw_base"].sum() / ex_china["announced_new_gw"].sum() * 100.0
        ax2.axvline(ex_rate, color=DARK_TEXT, linestyle=":", linewidth=1.2, zorder=1)
        ax2.annotate(
            f"Ex-China avg:\n{ex_rate:.1f}%",
            xy=(ex_rate, 0.35),
            xytext=(64, 0.20),
            fontsize=8.0,
            fontweight="bold",
            color=DARK_TEXT,
            arrowprops={"arrowstyle": "->", "color": DARK_TEXT, "lw": 0.9},
        )
    ax2.set_xlim(0, 112)
    ax2.set_yticks(y2)
    ax2.set_yticklabels(scores_by_rate["short_country"], color=DARK_TEXT, fontsize=9.5, fontweight="bold")
    ax2.set_xlabel("Physically Realizable Share of Target (%)", color=DARK_TEXT, fontsize=9)
    ax2.set_title("B. Share of 2026 to 2032 Target Realizable", color=NAVY, fontsize=10.5, fontweight="bold", loc="left")
    _apply_clean_style(ax2)

    fig.suptitle("Sovereign Grid Expansion: Official Promises vs. Physical Execution (2026 to 2032)", color=NAVY, fontsize=12, fontweight="bold", y=0.98)
    fig.text(0.01, 0.01, source_footer, fontsize=7.3, color=GRAY_TEXT)
    fig.tight_layout(rect=[0, 0.04, 1, 0.93])

    for ext in ("png", "svg"):
        p = output_dir / f"chart_01_announced_vs_realizable_gw.{ext}"
        fig.savefig(p, dpi=300)
        created.append(p)
    plt.close(fig)

    # ------------------------------------------------------------------
    # Chart 2: Execution Lag Score Decomposition by 4 Constraint Modules
    # ------------------------------------------------------------------
    sc_sorted = scores.sort_values("execution_lag_score", ascending=True)
    y = np.arange(len(sc_sorted))
    fig, ax = plt.subplots(figsize=(8.8, 4.8))
    p_contrib = sc_sorted["P_phys"] * 0.30
    g_contrib = sc_sorted["G_reg"] * 0.30
    f_contrib = sc_sorted["F_budget"] * 0.20
    s_contrib = sc_sorted["S_social"] * 0.20

    ax.barh(y, p_contrib, color=NAVY, label="Physical and Electronics (30%)")
    ax.barh(y, g_contrib, left=p_contrib, color=SLATE, label="Regulatory Permitting (30%)")
    ax.barh(y, f_contrib, left=p_contrib + g_contrib, color=GOLD, label="Fiscal Execution Gap (20%)")
    ax.barh(y, s_contrib, left=p_contrib + g_contrib + f_contrib, color=RUST, label="Social and Tariff Risk (20%)")

    for idx, total in enumerate(sc_sorted["execution_lag_score"]):
        ax.text(total + 1.2, idx, f"{total:.1f}", va="center", fontsize=9, fontweight="bold", color=DARK_TEXT)

    ax.set_xlim(0, 106)
    ax.set_yticks(y)
    ax.set_yticklabels(sc_sorted["short_country"], color=DARK_TEXT, fontsize=10, fontweight="bold")
    ax.set_xlabel("Composite Execution Lag Score (0 = No Friction, 100 = Severe Constraint)", color=DARK_TEXT, fontsize=9.5)
    ax.set_title("Execution Lag Score Decomposition Across Four Constraint Domains", color=NAVY, fontsize=12, fontweight="bold", loc="left", pad=12)
    ax.legend(frameon=False, loc="lower right", fontsize=8.5)
    _apply_clean_style(ax)
    fig.text(0.01, 0.01, source_footer, fontsize=7.5, color=GRAY_TEXT)
    fig.tight_layout(rect=[0, 0.04, 1, 1])

    for ext in ("png", "svg"):
        p = output_dir / f"chart_02_execution_lag_decomposition.{ext}"
        fig.savefig(p, dpi=300)
        created.append(p)
    plt.close(fig)

    # ------------------------------------------------------------------
    # Chart 3: Three-Scenario Unmet Grid Capacity Gap and Copper Demand
    # ------------------------------------------------------------------
    scen_order = ["baseline", "tight_policy", "social_fiscal_backlash"]
    agg_scen = (
        scenarios.groupby(["scenario_key", "scenario_label"], as_index=False)
        .agg(
            total_unmet_gw=("unmet_gw_gap", "sum"),
            total_cu_req_kt=("primary_copper_required_kt", "sum"),
        )
    )
    agg_scen["sort_ord"] = agg_scen["scenario_key"].map({k: i for i, k in enumerate(scen_order)})
    agg_scen = agg_scen.sort_values("sort_ord")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 4.3))
    labels = ["Baseline", "Tight Policy &\nExport Controls", "Social & Fiscal\nBacklash"]
    if len(agg_scen) != 3:
        labels = agg_scen["scenario_label"].tolist()
    x = np.arange(len(agg_scen))

    bars1 = ax1.bar(x, agg_scen["total_unmet_gw"], color=[SLATE, NAVY, RUST][: len(x)], width=0.52)
    for b in bars1:
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 20, f"{b.get_height():,.0f} GW", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=DARK_TEXT)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=8.5)
    ax1.set_ylabel("Unmet Grid Target Capacity (GW)", fontsize=9.5)
    ax1.set_ylim(0, agg_scen["total_unmet_gw"].max() * 1.18)
    ax1.set_title("A. Aggregate Unmet Grid Capacity", color=NAVY, fontsize=10.5, fontweight="bold")
    _apply_clean_style(ax1, grid_axis="y")

    bars2 = ax2.bar(x, agg_scen["total_cu_req_kt"], color=[SLATE, NAVY, RUST][: len(x)], width=0.52)
    for b in bars2:
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 220, f"{b.get_height():,.0f} kt", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=DARK_TEXT)
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=8.5)
    ax2.set_ylabel("Net Primary Copper Required (kt)", fontsize=9.5)
    ax2.set_ylim(0, agg_scen["total_cu_req_kt"].max() * 1.18)
    ax2.set_title("B. Grid-Only Primary Copper Demand", color=NAVY, fontsize=10.5, fontweight="bold")
    _apply_clean_style(ax2, grid_axis="y")

    fig.suptitle("Three-Scenario Physical Stress Test Across Tracked Economies (2026 to 2032)", color=NAVY, fontsize=12, fontweight="bold", y=0.98)
    fig.text(0.01, 0.01, source_footer, fontsize=7.5, color=GRAY_TEXT)
    fig.tight_layout(rect=[0, 0.05, 1, 0.93])

    for ext in ("png", "svg"):
        p = output_dir / f"chart_03_scenario_balance.{ext}"
        fig.savefig(p, dpi=300)
        created.append(p)
    plt.close(fig)

    # Extended production charts (Charts 4, 5, 6) when full processed data directory is supplied
    if data_dir is None:
        return created

    grid_p = data_dir / "physical_grid_capacity.csv"
    regs_p = data_dir / "regulatory_lag_log.csv"
    trade_p = data_dir / "equipment_trade_flows.csv"
    hist_p = data_dir / "historical_cycle_benchmarks.csv"

    # ------------------------------------------------------------------
    # Chart 4: Permitting Median vs. Transformer Lead-Time Breakdown
    # ------------------------------------------------------------------
    if grid_p.exists() and regs_p.exists():
        grid_df = pd.read_csv(grid_p)
        regs_df = pd.read_csv(regs_p)
        reg_med = regs_df.groupby("country", as_index=False).agg(median_permit_mo=("elapsed_months", "median"))
        m = grid_df[["country", "transformer_lead_time_months"]].merge(reg_med, on="country")
        m["short"] = m["country"].map(_short_country)
        m["effective_hw_mo"] = m["transformer_lead_time_months"] * 0.50
        m["total_stack"] = m["median_permit_mo"] + m["effective_hw_mo"]
        m = m.sort_values("total_stack", ascending=True)

        fig, ax = plt.subplots(figsize=(8.8, 4.6))
        y4 = np.arange(len(m))
        ax.barh(y4, m["median_permit_mo"], color=NAVY, label="Median Regulatory Permitting Lag (months)")
        ax.barh(y4, m["effective_hw_mo"], left=m["median_permit_mo"], color=RUST, label="Non-Overlapping Transformer Queue Delay (months)")
        for idx, row in enumerate(m.itertuples()):
            ax.text(row.total_stack + 1.5, idx, f"{row.median_permit_mo:.0f}m + {row.effective_hw_mo:.0f}m", va="center", fontsize=8.5, fontweight="bold", color=DARK_TEXT)
        ax.set_xlim(0, m["total_stack"].max() * 1.24)
        ax.set_yticks(y4)
        ax.set_yticklabels(m["short"], fontsize=10, fontweight="bold", color=DARK_TEXT)
        ax.set_xlabel("Stacked Pre-Energization Delay (Months)", fontsize=9.5, color=DARK_TEXT)
        ax.set_title("Regulatory Permitting Lag vs. Transformer Hardware Queue Delay", color=NAVY, fontsize=12, fontweight="bold", loc="left", pad=12)
        ax.legend(frameon=False, loc="lower right", fontsize=8.5)
        _apply_clean_style(ax)
        fig.text(0.01, 0.01, source_footer, fontsize=7.5, color=GRAY_TEXT)
        fig.tight_layout(rect=[0, 0.04, 1, 1])
        for ext in ("png", "svg"):
            p = output_dir / f"chart_04_permitting_vs_hardware_delays.{ext}"
            fig.savefig(p, dpi=300)
            created.append(p)
        plt.close(fig)

    # ------------------------------------------------------------------
    # Chart 5: HS 8504 Transformer Trade Asymmetry and China Dependence
    # ------------------------------------------------------------------
    if trade_p.exists():
        tr = pd.read_csv(trade_p)
        tr8504 = tr[tr["hs_code"] == 8504].copy()
        if not tr8504.empty:
            tr8504["short"] = tr8504["country"].map(_short_country)
            tr8504["net_trade_bn"] = (tr8504["export_value_usd_mn"] - tr8504["import_value_usd_mn"]) / 1000.0
            tr8504 = tr8504.sort_values("net_trade_bn", ascending=True)

            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.4))
            y5 = np.arange(len(tr8504))
            colors5 = [NAVY if v >= 0 else RUST for v in tr8504["net_trade_bn"]]
            ax1.barh(y5, tr8504["net_trade_bn"], color=colors5, height=0.58)
            ax1.axvline(0, color=DARK_TEXT, linewidth=0.9)
            for idx, v in enumerate(tr8504["net_trade_bn"]):
                offset = 1.2 if v >= 0 else -1.2
                ha = "left" if v >= 0 else "right"
                ax1.text(v + offset, idx, f"{v:+.1f}B", va="center", ha=ha, fontsize=8.2, fontweight="bold", color=DARK_TEXT)
            ax1.set_xlim(tr8504["net_trade_bn"].min() * 1.70, tr8504["net_trade_bn"].max() * 1.30)
            ax1.set_yticks(y5)
            ax1.set_yticklabels(tr8504["short"], fontsize=9.5, fontweight="bold", color=DARK_TEXT)
            ax1.set_xlabel("HS 8504 Net Export Balance (USD Billion)", fontsize=9)
            ax1.set_title("A. Electrical Transformer Net Trade Balance", color=NAVY, fontsize=10.5, fontweight="bold", loc="left")
            _apply_clean_style(ax1)

            ch_dep = tr8504[tr8504["top_partner_country"] == "China"].sort_values("top_partner_share_pct", ascending=True)
            y5b = np.arange(len(ch_dep))
            ax2.barh(y5b, ch_dep["top_partner_share_pct"], color=SLATE, height=0.55)
            for idx, v in enumerate(ch_dep["top_partner_share_pct"]):
                ax2.text(v + 1.5, idx, f"{v:.1f}%", va="center", fontsize=8.5, fontweight="bold", color=DARK_TEXT)
            ax2.set_xlim(0, 80)
            ax2.set_yticks(y5b)
            ax2.set_yticklabels(ch_dep["short"], fontsize=9.5, fontweight="bold", color=DARK_TEXT)
            ax2.set_xlabel("Share of HS 8504 Imports Sourced from China (%)", fontsize=9)
            ax2.set_title("B. Direct China Transformer Import Exposure", color=NAVY, fontsize=10.5, fontweight="bold", loc="left")
            _apply_clean_style(ax2)

            fig.suptitle("Global Power Hardware Asymmetry (UN Comtrade / OEC HS 8504)", color=NAVY, fontsize=12, fontweight="bold", y=0.98)
            fig.text(0.01, 0.01, source_footer, fontsize=7.3, color=GRAY_TEXT)
            fig.tight_layout(rect=[0, 0.04, 1, 0.93])
            for ext in ("png", "svg"):
                p = output_dir / f"chart_05_hs8504_hardware_asymmetry.{ext}"
                fig.savefig(p, dpi=300)
                created.append(p)
            plt.close(fig)

    # ------------------------------------------------------------------
    # Chart 6: 56-Year Historical Copper Real Price vs. Supply-Response Lag
    # ------------------------------------------------------------------
    if hist_p.exists():
        hist = pd.read_csv(hist_p).sort_values("year")
        if not hist.empty:
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9.6, 5.4), sharex=True, gridspec_kw={"height_ratios": [1.3, 1.0]})

            ax1.plot(hist["year"], hist["real_copper_price_usd_tonne"], color=NAVY, marker="o", linewidth=2.2, markersize=5, label="Real Copper Price (Constant 2010 USD/t)")
            ax1.fill_between(hist["year"], hist["real_copper_price_usd_tonne"], alpha=0.10, color=NAVY)
            for yr, lbl in [(1974, "1974 Peak\n$5,650"), (2011, "2011 Peak\n$8,550"), (2026, "2026 Peak\n$8,850\n($13.2k nom.)")]:
                sub = hist[hist["year"] == yr]
                if not sub.empty:
                    val = float(sub["real_copper_price_usd_tonne"].iloc[0])
                    ax1.annotate(lbl, xy=(yr, val), xytext=(yr - 4.5, val + 650), fontsize=7.8, fontweight="bold", color=RUST, arrowprops={"arrowstyle": "->", "color": RUST, "lw": 0.9})
            ax1.set_ylabel("Real Copper (2010 USD/t)", fontsize=9, color=DARK_TEXT)
            ax1.set_ylim(1000, 11200)
            ax1.set_title("56-Year Copper Benchmark: Record Real Prices vs. Lengthening Supply Lags (1970 to 2026)", color=NAVY, fontsize=10.4, fontweight="bold", loc="left", pad=8)
            ax1.legend(frameon=False, loc="upper left", fontsize=8.5)
            _apply_clean_style(ax1, grid_axis="y")

            ax2.bar(hist["year"], hist["global_mine_supply_growth_pct"], width=1.1, color=SLATE, alpha=0.85, label="Global Mine Supply Growth (%)")
            ax2.axhline(0, color=DARK_TEXT, linewidth=0.8)
            ax2.set_ylabel("Mine Growth (% YoY)", fontsize=9, color=SLATE)
            ax2.set_ylim(-0.7, 6.2)
            ax2.set_xlabel("Year", fontsize=9.5, color=DARK_TEXT)
            _apply_clean_style(ax2, grid_axis="y")

            ax2_r = ax2.twinx()
            ax2_r.plot(hist["year"], hist["supply_response_lag_years"], color=RUST, marker="s", linewidth=2.0, markersize=4.5, linestyle="--", label="Measured Supply-Response Lag (Years)")
            ax2_r.set_ylabel("Supply Lag (Years)", fontsize=9, color=RUST)
            ax2_r.spines["top"].set_visible(False)
            ax2_r.set_ylim(0, 14)

            lines1, labs1 = ax2.get_legend_handles_labels()
            lines2, labs2 = ax2_r.get_legend_handles_labels()
            ax2.legend(lines1 + lines2, labs1 + labs2, frameon=True, facecolor="white", edgecolor="#CBD2D9", loc="upper center", bbox_to_anchor=(0.38, 0.97), fontsize=7.8)

            fig.text(0.01, 0.01, "Source: World Bank Commodity Price Data (Pink Sheet), USGS Historical Statistics, ICSG (2026 mine growth ~1.5%), US BLS.", fontsize=7.3, color=GRAY_TEXT)
            fig.tight_layout(rect=[0, 0.03, 1, 1])
            for ext in ("png", "svg"):
                p = output_dir / f"chart_06_historical_copper_lag_1970_2026.{ext}"
                fig.savefig(p, dpi=300)
                created.append(p)
            plt.close(fig)

    return created


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate institutional 300 DPI charts.")
    parser.add_argument("--scores", type=Path, default=Path("data/processed/country_scores_2026_2032.csv"))
    parser.add_argument("--scenarios", type=Path, default=Path("data/processed/scenario_deficits.csv"))
    parser.add_argument("--data-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--output-dir", type=Path, default=Path("outputs/charts"))
    args = parser.parse_args()
    paths = generate_all_charts(args.scores, args.scenarios, args.output_dir, data_dir=args.data_dir)
    print(f"Generated {len(paths)} chart files in {args.output_dir}")


if __name__ == "__main__":
    main()
