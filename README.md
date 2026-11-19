# Sovereign Grid and Copper Execution Gap Index (2026 to 2032)

A primary-source physical, electrical, regulatory, fiscal, and social constraint model measuring where national electricity grid and copper supply promises fail against real-world execution limits.

## Why This Architecture Differs from Standard Financial Models

Standard macroeconomic and financial spreadsheets rely on historical price elasticities and government press releases. This system enforces four non-financial constraints directly:

1. **Physical and Electrical Conservation (`models/physics.py`):** Converts announced gigawatt and transmission targets into copper mass (kilotonnes), large power transformer MVA demand, secondary scrap limits, and grid resistive loss adjustments.
2. **Control-Theory Transport Dead-Time (`models/control_lag.py`):** Models permitting queues, power-equipment manufacturing queues, court injunctions, and pre-election electricity tariff freezes as explicit time delays and capital disbursement penalties.
3. **Cryptographic Primary-Source Provenance (`models/provenance.py`):** Every raw government budget PDF, regulatory log, or technical report is hashed (`SHA-256`) and logged in `data/sources_registry.csv`. Automated tests reject any processed row whose `source_id` is missing from the registry.
4. **Dual-Audit Outputs (`models/export_excel.py`, `dashboard/app.py`, `scripts/build_brief_pdf.py`):** Generates both a reproducible Python pipeline with 1,000-trial Monte Carlo sensitivity ranges and a live-formula Excel workbook (`models/execution_gap_model.xlsx`), 300 DPI static charts, a 1-page Executive Macro Brief PDF, and a live interactive Streamlit simulator.

## Repository Structure

```text
sovereign-grid-copper-index/
|-- data/
|   |-- raw/                  # Immutable primary PDFs, gazettes, and raw exports
|   |-- processed/            # Clean CSV schemas referencing verified source_id keys
|   `-- sources_registry.csv  # SHA-256 master citation and verification registry
|-- models/
|   |-- assumptions.json      # Transparent weights, bounds, engineering ratios, scenarios
|   |-- physics.py            # Copper mass balance, MVA requirements, grid loss equations
|   |-- control_lag.py        # Transport dead-time queue and political tariff-freeze model
|   |-- provenance.py         # SHA-256 hashing and referential integrity checker
|   |-- calculate_index.py    # Composite Execution Lag Score and Monte Carlo engine
|   |-- export_excel.py       # Live-formula institutional Excel workbook generator
|   `-- verify_outputs.py     # Automated provenance and mathematical bounds audit gate
|-- scripts/
|   |-- register_source.py    # CLI tool to hash and register raw downloaded sources
|   |-- generate_charts.py    # 300 DPI PNG and SVG institutional chart suite
|   `-- build_brief_pdf.py    # 1-page Executive Macro Brief PDF builder (<1 MB)
|-- dashboard/
|   `-- app.py                # Interactive Streamlit scenario stress-test simulator
|-- docs/                     # Scope definition and full mathematical methodology
|-- outputs/                  # Generated charts and compiled PDF reports
|-- outreach/                 # Staged outreach tracking log
|-- tests/                    # Automated pytest verification suite and synthetic fixtures
`-- .gsd/                     # Spec-driven roadmap and milestone verification state
```

## Quick Start

Install dependencies with `uv`:

```powershell
uv sync --python 3.12
```

Run the automated verification suite (tests physics, control lag, SHA-256 tamper detection, live Excel formulas, chart generation, and 1-page PDF compilation):

```powershell
uv run pytest
```

Register a downloaded primary government PDF or CSV into `data/sources_registry.csv`:

```powershell
uv run python scripts/register_source.py `
  --file data/raw/policy/example_budget.pdf `
  --source-id IN_MOF_2026_01 `
  --country India `
  --agency "Ministry of Finance" `
  --title "Union Budget Power Allocation 2026" `
  --date 2026-02-01 `
  --url "https://example.gov/budget.pdf"
```

Run the full production model once `data/processed/` CSVs are populated:

```powershell
uv run python -m models.calculate_index
uv run python -m models.verify_outputs --require-outputs
uv run python -m models.export_excel
uv run python scripts/generate_charts.py
uv run python scripts/build_brief_pdf.py
```

Launch the interactive scenario simulator locally:

```powershell
uv run streamlit run dashboard/app.py
```
