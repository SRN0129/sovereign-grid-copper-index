# Scope Definition: Sovereign Grid and Copper Execution Gap Index

## Core Research Question

Across five decisive economies over 2026 to 2032, what is the measurable gap between government-announced electricity grid expansion targets and the capacity physically allowed by power hardware lead times, refined copper supply, statutory permitting delays, fiscal disbursement rates, and social opposition?

## Fixed Version 1 Boundaries

* **Time Horizon:** 2026 to 2032 (7 calendar years, 84 months).
* **Physical Scope:**
  1. High-voltage power grid capacity (firm generation additions, high-voltage transmission circuit kilometers, and large power transformer MVA requirements).
  2. Refined copper mass balance (demand implied by grid targets minus secondary scrap recovery, compared against domestic mine and smelter supply schedules).
* **Country Selection (5 Sovereign Cases):**
  1. Primary local jurisdiction of the researcher's policy and governance work (primary statutory, budget, and tender access).
  2. United States (AI data-center power demand and transmission permitting constraints).
  3. China (primary copper refiner and power equipment manufacturer; export policy exposure).
  4. Chile or Peru (primary mined copper suppliers; water, ore-grade, and social litigation exposure).
  5. Germany or India (depending on Country 1; industrial electricity cost, fiscal subsidy pressure, and voter tariff sensitivity).

## Non-Negotiable Data Discipline Rules

1. No figure may enter `data/processed/` without a registered `source_id` in `data/sources_registry.csv`.
2. Every raw government PDF or public dataset must be saved in `data/raw/` and hashed with `scripts/register_source.py` (`SHA-256`).
3. No synthetic or placeholder numbers are ever stored in `data/processed/`. Synthetic test fixtures exist strictly under `tests/fixtures/`.
4. Every forecast must list three concrete, publicly observable 12-month events in `data/processed/policy_triggers_watchlist.csv` that would falsify the estimate.
