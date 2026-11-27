# Sovereign Grid and Copper Execution Gap Index (2026 to 2032)

A plain-language, primary-source model connecting electrical physics, transformer supply chains, permitting laws, utility budgets, and domestic voter politics across seven major countries from 2026 to 2032: **China, the United States, India, Germany, Chile, Peru, and the Democratic Republic of the Congo (DRC)**.

## Main Findings (Unified Model v1.0.0)

1. **Government Targets vs. Timely Delivery:** Official national plans across these seven countries promise **3,140.3 GW** of new power capacity and **677,000 km** of high-voltage transmission lines between 2026 and 2032. Accounting for real transformer waitlists, legal permitting durations, utility cash flow, and election-year power subsidies allows **2,429.9 GW** to finish on time (**710.4 GW** unbuilt). Inside China, centralized state grid funding and domestic factories deliver **95.3%** on schedule (**1,905.8 GW** of **2,000.0 GW**). Outside China, the other six countries miss **54.0%** of their combined target (**524.1 GW** built out of **1,140.3 GW**, leaving **616.2 GW** unbuilt).
2. **Transformer Manufacturing and Trade Dependence:** China manufactures over **60%** of the world's large power transformers (**USD +46.2 billion** HS 8504 net trade surplus; **11-month** domestic wait vs. **18 to 46 months** elsewhere) and is the #1 foreign supplier to India (**64.1%**), Chile (**47.0%**), Peru (**42.0%**), the DRC (**38.0%**), and Germany (**24.8%**).
3. **Global Mined Copper Shortage (7.13 Million Tonnes):** Planned grids in these seven countries require **12,563.6 kt** of new mined copper after counting **32%** recycled copper scrap. Across 56 years of history (1970 to 2026), copper mine opening delays more than doubled from **5 years** in the 1970s to **11.5 years** in 2026, holding world mine supply growth to **1.5% per year** despite record prices (**USD 8,850/t** in constant 2010 dollars; **USD 13,200/t** nominal). Combining deliverable world grid demand with regular non-grid and maintenance copper demand leaves a **-7,130.6 kt (-7.13 Mt)** cumulative primary copper deficit from 2026 to 2032.

## Key Deliverables Ready to Read

* **2-Page Executive Summary PDF:** `outputs/reports/Executive_Summary_2Page.pdf`
* **19-Page Full Research Report PDF:** `outputs/reports/Sovereign_Grid_Copper_Execution_Gap_2026.pdf`
* **Web / Markdown Full Report:** `outputs/reports/Sovereign_Grid_Copper_Execution_Gap_2026.md`
* **1-Page Outreach Summary Card PDF:** `outputs/reports/Executive_Macro_Brief_1Page.pdf`
* **7-Tab Live-Formula Excel Model:** `models/execution_gap_model.xlsx`
* **Interactive Scenario Simulator:** `dashboard/app.py`
* **Repository Audit & Loophole Closure Log:** `docs/verification_and_audit_log.md`
* **Macro Investor Outreach Tracker & Messages:** `outreach/outreach_tracker.csv` and `outreach/outreach_messages.md`

## How the Repository Connects Every Step

1. **Step 1 (Electrical Physics & Copper Mass in `models/physics.py`):** Reads `engineering_coefficients.csv`, `country_targets.csv`, and `physical_grid_capacity.csv` to convert promised power and line kilometers into gross generation (adjusted for resistive line losses), substation transformer MVA demand, and net mined copper weight after 32% scrap recycling.
2. **Step 2 & Step 3 (Equipment Trade, Permits, and Budgets in `models/control_lag.py`):** Connects `equipment_trade_flows.csv`, `regulatory_lag_log.csv` (23 named projects with median and P90 waits), and `policy_budget_audit.csv` (disbursement shares and utility net margins) into project wait times and effective capital execution.
3. **Step 4 (Voter Power Bills, Protests, and 56-Year History in `models/calculate_index.py`):** Connects `political_tariff_calendar.csv`, `social_friction_events.csv`, `copper_supply_schedule.csv`, and `historical_cycle_benchmarks.csv` (1970 to 2026) to compute country Constraint Scores (0 to 100), 1,000-trial Monte Carlo ranges, domestic grid-share copper balances, and the global 2026 to 2032 primary copper balance (`global_copper_balance_2026_2032.csv`).
4. **Step 5 to Step 7 (Verification, Reports, Simulator, and Monthly Tracking):** Every raw source file in `data/raw/` (27 official records) is verified by SHA-256 hash via `models/verify_outputs.py`. All charts, PDFs, Excel formulas, and Streamlit tabs read directly from the same verified model outputs.

## Quick Start Commands

Install dependencies with `uv`:

```powershell
uv sync --python 3.12
```

Run the full model, sensitivity proof, Excel export, charts, PDF reports, monthly update, and automated test suite:

```powershell
uv run python -m models.calculate_index
uv run python scripts/step5_sensitivity_audit.py
uv run python -m models.export_excel
uv run python scripts/generate_charts.py
uv run python scripts/build_brief_pdf.py
uv run python scripts/build_monograph_pdf.py
uv run python scripts/build_monthly_update.py
uv run python -m models.verify_outputs --require-outputs
uv run pytest -v
```

Launch the interactive scenario simulator locally:

```powershell
uv run streamlit run dashboard/app.py
```
