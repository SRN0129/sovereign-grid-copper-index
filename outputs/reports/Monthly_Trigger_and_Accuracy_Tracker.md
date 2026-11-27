# Monthly Trigger and Model Accuracy Tracker (As of 2026-11-27)

This monthly log tracks whether real-world government budgets, court rulings, election power subsidies, and mine permits are moving each country toward faster delivery (`-Lag`) or deeper delay (`+Lag`) relative to Unified Model `v1.0.0`.

## 1. Current Baseline Snapshot (2026 to 2032)

* **Seven-Country Promised Capacity:** `3,140.3 GW`
* **Deliverable Capacity on Time:** `2,429.9 GW` (`710.4 GW` unbuilt)
* **Shortfall Outside China (6 Countries):** `54.0%`
* **Cumulative 7-Year Global Primary Copper Balance:** `-7,130.6 kt` (`-7.13 Mt`)

| Country | Constraint Score (0-100) | Promised (GW) | Deliverable (GW) | Timely Share | Domestic Grid Cu Balance (kt) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **DRC** | 83.5 | 4.8 | 1.6 | 32.3% | +5,883 |
| **United States** | 70.0 | 525.0 | 219.7 | 41.8% | -658 |
| **Peru** | 67.8 | 8.5 | 3.7 | 43.9% | +4,125 |
| **Germany** | 56.9 | 200.0 | 78.2 | 39.1% | -703 |
| **Chile** | 54.6 | 22.0 | 10.7 | 48.5% | +9,075 |
| **India** | 40.2 | 380.0 | 210.2 | 55.3% | -1,658 |
| **China** | 6.9 | 2,000.0 | 1,905.8 | 95.3% | -4,375 |

## 2. Active 21-Event Watchlist Status

| Trigger ID | Country | Public Event to Verify | Decision Window | Current Status | Score Shift if Triggered | Official Source |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `IND_T01` | India | 2027 Uttar Pradesh Punjab and Gujarat state assembly election manifestos expand free household or agricultural electricity units without upfront treasury transfers | 2027 Q1 to Q2 | Upcoming electoral cycle | +Lag (7.5 pts) | State Budget Documents and SERC Tariff Orders |
| `IND_T02` | India | Central RDSS grant disbursement crosses 65 percent of INR 97631 crore Gross Budgetary Support with verified DISCOM smart-meter loss reduction below 13 percent | 2027 Q3 | Currently at ~38 percent disbursed | -Lag (-6.5 pts) | Ministry of Power RDSS Portal and PIB Releases |
| `IND_T03` | India | China imposes export licensing on CRGO electrical steel or India commissions >150 ktpa domestic CRGO production reducing transformer lead times below 12 months | 2027 Q1 to Q4 | CRGO import dependent | +Lag or -Lag (8.0 pts) | DGFT Trade Notices and IEEMA Quarterly Index |
| `USA_T01` | United States | U.S. Congress passes binding federal interstate transmission siting and cost-allocation reform overriding single-state PUC vetoes | 2027 Q1 to Q3 | Pending legislative debate | -Lag (-10.0 pts) | Congressional Record and FERC Rulemaking Docket |
| `USA_T02` | United States | PJM or MISO capacity auction spike triggers state governor moratorium on socializing AI data-center transmission costs onto household utility bills | 2027 Q1 to Q2 | Rising capacity prices | +Lag (6.5 pts) | PJM Interconnection Reports and State PUC Orders |
| `USA_T03` | United States | Federal appellate court or Supreme Court issues final binding decision allowing Resolution Copper Oak Flat land transfer to enter construction | 2027 Q2 to Q4 | Active federal litigation | -Lag (-5.5 pts) | U.S. Federal Court Docket and USFS Record |
| `CHN_T01` | China | MOFCOM extends formal export licensing or quotas from minor critical minerals to refined copper cathodes or UHV power transformers (HS 8504) | 2027 Q1 to Q4 | Active minor-mineral controls only | +Lag (Global) (12.0 pts) | MOFCOM Official Export Control Bulletins |
| `CHN_T02` | China | State Grid (SGCC) FY2026-2027 realized capital expenditure stays above 95 percent of its RMB 800 billion/yr 15th FYP run-rate | 2027 Q1 | Tracking on schedule | -Lag (-3.5 pts) | SGCC Annual Report and SASAC Releases |
| `CHN_T03` | China | NDRC enforces mandatory inter-provincial spot power clearing reducing western wind and solar curtailment below 5 percent | 2027 Q2 to Q3 | Provincial curtailment persistent | -Lag (-4.5 pts) | National Energy Administration (NEA) Bulletins |
| `DEU_T01` | Germany | Bundestag extends EUR 6.5 billion KTF transmission grid-fee subsidy and EU-minimum household electricity tax relief into FY2028 budget | 2027 Q2 to Q3 | Temporary relief active | -Lag (-5.0 pts) | German Federal Ministry of Finance (BMF) Budget Law |
| `DEU_T02` | Germany | Bundesnetzagentur queue maturity pruning clears >150 GW of speculative BESS applications cutting industrial grid connection waits below 24 months | 2027 Q1 to Q3 | Maturity rules newly deployed | -Lag (-7.0 pts) | Bundesnetzagentur Quarterly Grid Expansion Monitor |
| `DEU_T03` | Germany | SuedLink underground HVDC trenching and cable installation falls >12 months behind schedule due to subsea/DC cable supplier shortages | 2027 Q2 to Q4 | All 15 permits granted Oct 2025 | +Lag (6.0 pts) | TenneT and TransnetBW Project Progress Reports |
| `CHL_T01` | Chile | SEA grants Environmental Qualification Resolutions (RCA) for Escondida and El Abra multi-billion-dollar expansions in under 24 months under Kast administration | 2027 Q1 to Q4 | Historic SEIA submission surge | -Lag (-8.5 pts) | SEA (SEIA) Official Public Registry |
| `CHL_T02` | Chile | Codelco annual copper production falls below 1.25 million metric tonnes due to El Teniente and Chuquicamata structural project delays | 2027 Q1 to Q2 | Aging ore grades and high debt | +Lag (6.0 pts) | Cochilco Monthly Statistical Bulletin and Codelco Filings |
| `CHL_T03` | Chile | Household bill backlash forces Congress to reinstate a new statutory electricity tariff freeze extending Law 21.833 stabilization liabilities | 2027 Q2 to Q4 | Post-unfreeze CPI squeeze active | +Lag (7.0 pts) | CNE Tariff Reports and Diario Oficial de Chile |
| `PER_T01` | Peru | MINEM re-issues Tia Maria exploitation authorization following Mining Council Resolution 236-2026 reassessment and Tambo Valley strikes halt Arequipa highways | 2026 Q4 to 2027 Q2 | Permit annulled Mar 2026 | +Lag (9.0 pts) | MINEM Resolutions and Defensoria del Pueblo Reports |
| `PER_T02` | Peru | Southern Mining Corridor experiences >45 cumulative highway blockade days in 2027 cutting Las Bambas concentrate shipments by >15 percent | 2027 Q1 to Q4 | High post-election regional tension | +Lag (8.0 pts) | Defensoria del Pueblo Monthly Conflict Bulletin |
| `PER_T03` | Peru | ProInversion awards and achieves financial close on >USD 1.0 billion of 500 kV southern mining transmission packages on schedule | 2027 Q2 to Q3 | Bidding rounds active | -Lag (-5.5 pts) | ProInversion and COES-SINAC Official Notices |
| `COD_T01` | DRC | Kinshasa expands 2025-2026 cobalt export quotas to include temporary copper cathode export restrictions or windfall royalty hikes during revenue audits | 2027 Q1 to Q3 | Cobalt quotas and audits active | +Lag (11.0 pts) | DRC Ministry of Mines Decrees and Official Gazette |
| `COD_T02` | DRC | Lobito Corridor Atlantic rail achieves sustained commercial export throughput exceeding 300 ktpa of Katanga copper bypassing congested southern roads | 2027 Q2 to Q4 | Rail rehabilitation advancing | -Lag (-7.0 pts) | Lobito Corridor Concessionaire and AfDB Reports |
| `COD_T03` | DRC | World Bank USD 250M Inga 3 prep phase reaches binding developer consortium close or SNEL-private miner refurbishments add >250 MW firm Katanga power | 2027 Q2 to Q4 | Inga 3 stalled >11 years | -Lag (-8.5 pts) | World Bank Project Portal and Ivanhoe/SNEL Disclosures |

## 3. Monthly 10-Minute Update Procedure

1. Check the official verification portals listed in the final column above on the first business day of each month.
2. If a trigger event has occurred, archive the official notice PDF/text in `data/raw/`, register its SHA-256 hash via `scripts/register_source.py`, and update the corresponding input CSV in `data/processed/` plus `current_status` in `policy_triggers_watchlist.csv`.
3. Re-run `uv run python -m models.calculate_index`, `uv run python -m models.export_excel`, `uv run python scripts/generate_charts.py`, `uv run python scripts/build_brief_pdf.py`, `uv run python scripts/build_monograph_pdf.py`, and `uv run python scripts/build_monthly_update.py`.
4. Run `uv run pytest` to verify all integrity gates before committing the monthly accuracy update.
