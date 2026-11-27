# Repository Audit and Loophole Closure Log (Model v1.0.0)

This log documents the full end-to-end repository audit conducted across `data/`, `models/`, `scripts/`, `dashboard/`, `outputs/`, `docs/`, and `tests/` to eliminate every mathematical, data-wiring, visual, and language loophole.

## 1. Eight Structural and Mathematical Loopholes Found and Closed

1. **Previously Disconnected Input Tables Connected Directly to the Engine:**
   * *Issue Found:* Earlier versions left `engineering_coefficients.csv`, `equipment_trade_flows.csv`, and `historical_cycle_benchmarks.csv` as standalone audit files rather than feeding them directly into `models/calculate_index.py`.
   * *Fix Implemented:* `models/calculate_index.py` now reads `engineering_coefficients.csv` via `_sync_engineering_from_csv()`, integrates `equipment_trade_flows.csv` (`HS 8504` transformer import share and single-country China dependence) directly into `P_phys` and trade-shock scenarios, and feeds `historical_cycle_benchmarks.csv` (`1.5%/yr` constrained 2026 mine growth and `11.5-year` supply lag) into `_build_global_copper_balance()` to generate `data/processed/global_copper_balance_2026_2032.csv`.

2. **Contradictory Copper Surplus vs. Copper Shortage Closed:**
   * *Issue Found:* Earlier tables compared grid copper demand (`12,564 kt`) against 100% of total mined copper (`>86,000 kt`), displaying a misleading `+85,597 kt` surplus while the text claimed a copper shortage.
   * *Fix Implemented:* `models/calculate_index.py` now accounts for historical mine schedule slippage (`3%/yr` plus `historical_avg_slippage_years`), power grids' verified **28%** share of total copper supply (`grid_share_of_total_copper_supply = 0.28`, since 72% is consumed by existing grid upkeep, buildings, factories, electronics, and vehicles), and models total global primary copper supply vs. total global demand year-by-year in `global_copper_balance_2026_2032.csv`. Every major grid builder shows a domestic grid-copper deficit (`China -4,375.5 kt`, `India -1,658.0 kt`, `Germany -703.0 kt`, `US -657.5 kt`), and cumulative 2026 to 2032 world primary copper falls **-7,130.6 kt (-7.13 Mt)** short.

3. **Backwards Export-Control Penalty on Domestic Chinese Grid Fixed:**
   * *Issue Found:* Setting `export_control_flag = 1` on China previously penalized China's own domestic State Grid permitting score (`G_reg`) for China's outbound export controls.
   * *Fix Implemented:* Outbound mineral/hardware export controls no longer penalize a net transformer exporter's domestic grid buildout (`hardware_import_exposure_pct < 15%`); instead, foreign hardware-importing countries experience supply-chain penalties during `tight_policy`, while domestic resource-nationalism export halts (such as in the DRC) continue to penalize domestic execution.

4. **Non-Physical `tight_policy` Deliverable GW Bug Fixed:**
   * *Issue Found:* Multiplying announced demand by `1.15` in `tight_policy` previously caused modeled deliverable GW to rise above `baseline` even though permitting and transformer delays worsened.
   * *Fix Implemented:* Deliverable GW in stressed scenarios is now bounded by each country's physical and administrative throughput ceiling (`min(scen_demand_gw, base_gw * scen_lag.physically_realizable_share)`), and `models/verify_outputs.py` enforces strict scenario monotonicity automatically.

5. **Unused Processed CSV Columns Wired Into Subscores and Monte Carlo:**
   * *Issue Found:* Four informative columns (`state_utility_net_margin_pct`, `p90_permitting_months`, `stalled_gw_or_kt_copper`, and `demand_sigma_pct`) were stored in CSV/JSON files without affecting scores.
   * *Fix Implemented:* All four are now live inputs in `compute_country_subscores()` and `_run_country_monte_carlo()` (producing `primary_copper_p10_kt` and `primary_copper_p90_kt`).

6. **Duplicate Scoring Formulas Between CLI and Streamlit Dashboard Unified:**
   * *Issue Found:* `dashboard/app.py` previously re-implemented subscore equations separately from `models/calculate_index.py`, risking silent drift.
   * *Fix Implemented:* `dashboard/app.py` now imports and calls `compute_country_subscores()` directly from `models/calculate_index.py`.

7. **Hardcoded Numbers and Table Header Overlaps Removed From PDF Builders:**
   * *Issue Found:* Earlier PDF scripts contained hardcoded scores from prior runs and single-line table headers that touched cell borders.
   * *Fix Implemented:* Both `scripts/build_brief_pdf.py` (`Executive_Summary_2Page.pdf` and `Executive_Macro_Brief_1Page.pdf`) and `scripts/build_monograph_pdf.py` (`Sovereign_Grid_Copper_Execution_Gap_2026.pdf`, 19 pages) dynamically compute every score, GW figure, scrap rate (`32%`), annual budget (`USD 220.9B/yr`), and copper balance from `data/processed/` and `models/assumptions.json`, with wrapped multi-line table headers visually verified page by page.

8. **Plain Generalist Working Language and Connected Narrative Enforced:**
   * *Issue Found:* Earlier text relied on dense finance/academic phrasing and disconnected bullet compilations.
   * *Fix Implemented:* Rewrote all charts, summaries, reports, and documentation in direct, literal, everyday language from an Applied Physical Science & Electronics and Indian Policy/Governance Consulting perspective, connecting Steps 1 through 7 with explicit chapter-to-chapter cause-and-effect boxes and zero metaphors or em dashes.

## 2. Unified Cross-Deliverable Verification Table (v1.0.0)

Every deliverable below has been cross-checked against `data/processed/country_scores_2026_2032.csv` and `data/processed/global_copper_balance_2026_2032.csv`:

| Country | `P_phys` | `G_reg` | `F_budget` | `S_social` | Constraint Score | Target (GW) | Deliverable (GW) | Timely Share | Domestic Grid Cu Balance (kt) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **DRC** | 86.67 | 82.79 | 100.00 | 63.46 | **83.53** | 4.8 | 1.55 | 32.3% | +5,882.9 |
| **United States** | 79.81 | 78.93 | 51.95 | 59.92 | **70.00** | 525.0 | 219.71 | 41.8% | -657.5 |
| **Peru** | 79.06 | 57.84 | 59.41 | 74.08 | **67.77** | 8.5 | 3.73 | 43.9% | +4,125.0 |
| **Germany** | 54.79 | 81.98 | 41.96 | 37.57 | **56.94** | 200.0 | 78.20 | 39.1% | -703.0 |
| **Chile** | 75.42 | 32.35 | 57.32 | 53.94 | **54.58** | 22.0 | 10.67 | 48.5% | +9,075.0 |
| **India** | 37.41 | 28.33 | 56.66 | 45.51 | **40.16** | 380.0 | 210.22 | 55.3% | -1,658.0 |
| **China** | 5.62 | 7.82 | 10.77 | 3.77 | **6.94** | 2,000.0 | 1,905.80 | 95.3% | -4,375.5 |
| **7-Country Total** | | | | | | **3,140.3** | **2,429.88** | **77.4% (46.0% ex-China)** | **-7,130.6 kt Global 7-Yr Balance** |

## 3. Automated Gate Status

* **SHA-256 Primary Source Integrity (`27` files in `data/raw/`):** `PASS`
* **Bounds, Percentile, and Scenario Monotonicity (`models/verify_outputs.py --require-outputs`):** `PASS`
* **Weight-Regime Sensitivity Rank Stability (`5` regimes, Spearman `0.9286` to `1.0000`, `p <= 0.0025`):** `PASS`
* **7-Tab Live-Formula Excel Export (`models/execution_gap_model.xlsx`):** `PASS`
* **Visual & Page-Count Verification (`Executive_Summary_2Page.pdf = 2 pages`, `Executive_Macro_Brief_1Page.pdf = 1 page`, `Sovereign_Grid_Copper_Execution_Gap_2026.pdf = 19 pages`):** `PASS`
* **Headless Streamlit Simulator (`dashboard/app.py` via `AppTest`):** `PASS`
