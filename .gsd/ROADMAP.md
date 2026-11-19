# Execution Roadmap (Steps 0 to 7)

- [x] **Step 0 (Workspace and Toolchain Setup):** Repository structure, uv Python 3.12 lockfile, cryptographic provenance checker, physics and control-lag engine, live-formula Excel exporter, chart and 1-page PDF builders, Streamlit dashboard, pytest verification suite, and private GitHub repository push.
- [ ] **Step 1 (Country Selection and Engineering Baseline):** Lock 5 countries, archive IEA/USGS/ICSG primary reports, populate `country_targets.csv` and `engineering_coefficients.csv`.
- [ ] **Step 2 (Physical Grid and Copper Supply Collection):** Populate `physical_grid_capacity.csv`, `equipment_trade_flows.csv`, and `copper_supply_schedule.csv` from grid operators, UN Comtrade, Cochilco/MINEM, and NI 43-101 filings.
- [ ] **Step 3 (Policy, Budget, and Permitting Audit):** Archive national budgets and environmental registries; populate `policy_budget_audit.csv` and `regulatory_lag_log.csv`.
- [ ] **Step 4 (Social, Political, and Historical Audit):** Populate `social_friction_events.csv`, `political_tariff_calendar.csv`, and `historical_cycle_benchmarks.csv` (1970 to 1982 and 2002 to 2012).
- [ ] **Step 5 (Production Model Run and Trigger Watchlist):** Execute `calculate_index.py`, `verify_outputs.py --require-outputs`, `export_excel.py`, and finalize `policy_triggers_watchlist.csv`.
- [ ] **Step 6 (Monograph, 1-Page Brief, Charts, and Live Dashboard):** Generate 300 DPI charts, write 15 to 20 page monograph, compile 1-page PDF brief, and deploy Streamlit dashboard.
- [ ] **Step 7 (Audit, Staged Outreach, and Monthly Updates):** Complete external peer review, execute Wave 1 and Wave 2 outreach logged in `outreach/outreach_tracker.csv`, and publish 3 monthly tracking updates.
