# Methodology: Connecting Electrical Physics, Permitting, Budgets, and Politics

Every equation in this repository is stored with transparent parameters in `models/assumptions.json`, implemented in `models/`, and mirrored in `models/execution_gap_model.xlsx`. All processed CSV inputs in `data/processed/` are directly ingested into the calculation pipeline so there are zero disconnected tables or unused columns.

## 1. Electrical Physics and Copper Mass Conservation (`models/physics.py`)

When electricity moves across transmission and distribution wires, electrical resistance converts a fraction `l` of generated power into heat. Delivering usable net power `GW_net` therefore requires building gross generation capacity:

```text
GW_gross = GW_net / (1 - l)
```

Using verified engineering coefficients from `data/processed/engineering_coefficients.csv`, total copper demand (in kilotonnes, `kt`) over the 7-year window (2026 to 2032) sums three physical uses:

1. **Power generation copper:** `GW_gross * copper_tonnes_per_mw(generation_mix)` (`4.0 t/MW` solar, `6.0 t/MW` onshore wind, `9.0 t/MW` offshore wind, `1.1 t/MW` natural gas, `0.7 t/MW` nuclear, `3.8 t/MW` mixed grid).
2. **High-voltage transmission copper:** `(announced_transmission_km * copper_tonnes_per_km_hv) / 1000` (`3.5 t/circuit-km` base).
3. **Substation transformer copper:** `(GW_gross * mva_per_gw * copper_tonnes_per_mva) / 1000` (`2,400 MVA/GW` at `0.35 t/MVA`).

Subtracting the verified global secondary copper scrap share `s = 0.32` (`32%`) leaves net mined copper needed for planned grids:

```text
Copper_primary_kt = Copper_total_kt * (1 - s)
```

The Large Power Transformer (LPT) deficit ratio measures the share of 7-year required transformer MVA that domestic factories cannot supply without imports, cross-checked against HS 8504 customs trade balances and single-country supplier reliance in `data/processed/equipment_trade_flows.csv`.

## 2. Project Queues, Utility Cash Flow, and Voter Tariff Politics (`models/control_lag.py`)

Power lines and mines clear through sequential and partially overlapping waits:

```text
total_cycle_months = permit_median_months + transformer_wait_months * (1 - overlap_factor) + base_build_months + injunction_delay_months
```

Where `overlap_factor = 0.50`, `base_build_months = 24.0`, and `injunction_delay_months = 14.0` when active court injunctions exist in `data/processed/regulatory_lag_log.csv`.

Voter resistance to higher household electricity bills is modeled from `data/processed/political_tariff_calendar.csv` using:
* The gap between household electricity inflation and median wage growth (`electricity_cpi_yoy_pct - median_wage_growth_yoy_pct`),
* Months remaining until the next national or major state election cycle, and
* Count of government electricity tariff freezes or emergency bill subsidies in the past 10 years.

Higher tariff-freeze probability reduces effective utility capital spending (`22%` capex penalty at full freeze). Because national grids continuously complete projects already in progress while new projects enter the queue, the share of 2026 to 2032 targets completed on time combines a steady-state time factor and a 50/50 public-private budget factor:

```text
time_realization = T_ideal / (T_ideal + 0.50 * extra_delay_months)
fiscal_factor    = 0.50 + 0.50 * effective_budget_ratio
realizable_share = clip(time_realization * fiscal_factor, 0.15, 1.00)
```

## 3. Four-Pillar Constraint Score (`models/calculate_index.py`)

Each raw indicator is scaled linearly onto `[0, 100]` using bounds in `models/assumptions.json`, where `0` represents minimal delay and `100` represents severe delay:

```text
Execution_Lag_Score = 0.30 * P_phys + 0.30 * G_reg + 0.20 * F_budget + 0.20 * S_social
```

* **`P_phys` (30%, Hardware & Grid Limits):** Transformer delivery wait (`35%`), grid connection queue non-completion rate (`25%`), domestic LPT factory deficit (`25%`), and HS 8504 foreign import exposure (`15%`).
* **`G_reg` (30%, Permitting & Legal Delays):** Median permitting months (`65%`), 90th-percentile severe project delay tail (`25%`), and domestic resource-nationalism export-restriction risk (`10%`, applied only to hardware-importing resource states so net hardware exporters like China are not penalized domestically for their own outbound export rules).
* **`F_budget` (20%, Budget & Utility Finances):** Shortfall between announced and disbursed grid budgets (`70%`) plus state utility net operating margin distress (`30%`).
* **`S_social` (20%, Protests & Power-Bill Politics):** Annual social conflict/protest incidents (`35%`), stalled GW or kt of copper (`15%`), household electricity-over-wage squeeze (`25%`), and modeled tariff-freeze probability (`25%`).

## 4. Domestic Grid-Share Copper Balance and Global Primary Copper Balance

Power grids historically use **28%** (`grid_share_of_total_copper_supply = 0.28`) of total copper supply, while **72%** goes to existing grid upkeep, construction wiring, industrial machinery, electronics, and vehicles. Domestic mine schedules in `data/processed/copper_supply_schedule.csv` are adjusted for historical mine slippage (`3%/yr` compounded) and `historical_avg_slippage_years` before comparing each country's grid-allocated domestic supply against its grid copper requirement (`domestic_grid_copper_balance_kt`).

At the global level, `models/calculate_index.py` reads the 2026 constrained global mine growth rate (`1.5%/yr`) and `11.5-year` supply response lag directly from `data/processed/historical_cycle_benchmarks.csv` to build `data/processed/global_copper_balance_2026_2032.csv`. Adding deliverable grid copper demand across our 7 countries, rest-of-world grid additions, and non-grid economy copper demand (`20,750 kt` in 2026 growing `2.6%/yr`) against `23,000 kt` of 2026 world mined supply growing at `1.5%/yr` yields annual primary copper deficits from **-72.7 kt** (2026) to **-2,011.8 kt** (2032), or **-7,130.6 kt (-7.13 Mt)** cumulatively.

## 5. Scenario Monotonicity and Monte Carlo Uncertainty

Three deterministic scenarios (`baseline`, `social_fiscal_backlash`, and `tight_policy`) test policy, social, and trade shocks while enforcing physical capacity ceilings so stricter targets paired with worse delays never artificially inflate delivered GW. A fixed-seed 1,000-trial Monte Carlo simulation perturbs demand (`demand_sigma_pct`), permitting waits, hardware lead times, and budget execution to produce reproducible `P10`, `P50`, and `P90` ranges for both gigawatts and primary copper demand.
