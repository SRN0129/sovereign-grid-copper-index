# Scope Definition: Seven-Country Power Grid and Copper Audit (2026 to 2032)

## Core Question

Between 2026 and 2032, how much of the new electricity generation and high-voltage grid capacity promised by seven major governments can actually be built on time once we account for transformer factory limits, mined copper supply, permitting laws, utility budgets, election-year power subsidies, and local community protests?

## Author Perspective

This project combines two practical backgrounds that rarely sit together in macroeconomic research:

1. **Applied Physical Science and Electronics:** Checking high-voltage power lines, resistive energy losses, transformer MVA ratings, electrical steel limits, and copper mass directly from basic physics rather than assuming money automatically creates equipment.
2. **Policy and Governance Consulting:** Drawing on day-to-day policy and political consulting experience in India while analyzing comparative politics across all seven countries. Every country is evaluated at two levels at once: its international trade and geopolitical position, and its internal government structure, utility finances, voter power-bill sensitivity, and community land/water disputes.

## Locked Seven-Country System (2026 to 2032)

* **Time Window:** 2026 through 2032 (7 years, 84 months).
* **Physical Coverage:** High-voltage grid additions (gigawatts of generation, kilometers of high-voltage transmission, and MVA of power transformers) plus primary mined copper mass balances (country-level grid copper balances and world mined supply vs. total demand).

| Functional Group | Countries | Role in the Global Power and Copper System |
| :--- | :--- | :--- |
| **Top Three Copper Miners (>50% of World Mine Output)** | **Chile, Democratic Republic of the Congo (DRC), Peru** | Supply most of the world's traded copper ore and cathodes while facing aging ore grades, desert water limits, local road blockades, power shortages, and export rules. |
| **Dominant Refining and Transformer Manufacturer** | **China** | Produces over 60% of large power transformers and 48% of refined copper while building 2,000 GW of domestic capacity under centralized state grid budgets, creating severe copper import needs. |
| **Fastest-Growing Large Emerging Grid** | **India** | Tests shared federal-state constitutional power rules, cash-losing state distribution utilities (DISCOMs), election-year free-electricity promises, and imported Chinese transformer steel. |
| **Largest AI Data-Center Demand Builder** | **United States** | Tests rapid data-center load growth against 80% large-transformer import dependence, 50-state regulatory vetoes, 5-year interconnection queues, and voter pushback on utility bills. |
| **Largest European Industrial Grid Builder** | **Germany** | Tests post-Russian-gas industrial electrification against 80-month historical permit queues, expensive underground HVDC cable laws, and federal coalition budget compromises. |

## Data Integrity Rules

1. Every number in `data/processed/` traces to an official source registered in `data/sources_registry.csv`.
2. Every raw source file in `data/raw/` (27 records) is verified by a `SHA-256` hash checked automatically by `models/verify_outputs.py`.
3. Synthetic test fixtures exist strictly inside `tests/fixtures/` for unit testing and never mix with production data.
4. Every country score is paired with three concrete, publicly verifiable 12-month events in `data/processed/policy_triggers_watchlist.csv`.
