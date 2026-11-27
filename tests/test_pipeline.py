"""Automated verification suite for physics, control lag, provenance, Excel, charts, PDFs, outreach, and style."""

from __future__ import annotations

from pathlib import Path

import openpyxl
import pandas as pd
import pytest

from models.calculate_index import load_assumptions, run_model
from models.control_lag import compute_control_lag
from models.export_excel import export_live_excel
from models.physics import compute_physical_requirements, gross_generation_for_losses
from models.provenance import register_raw_file, verify_provenance
from models.verify_outputs import verify_model_outputs
from scripts.build_brief_pdf import build_executive_brief
from scripts.generate_charts import generate_all_charts

ROOT = Path(__file__).resolve().parent.parent
ASSUMPTIONS_PATH = ROOT / "models" / "assumptions.json"
FIXTURES_DIR = ROOT / "tests" / "fixtures"


def test_gross_generation_loss_conservation():
    gross = gross_generation_for_losses(100.0, 10.0)
    assert pytest.approx(gross * 0.90, rel=1e-6) == 100.0


def test_physical_copper_mass_conservation():
    assumptions = load_assumptions(ASSUMPTIONS_PATH)
    res = compute_physical_requirements(
        announced_new_gw=100.0,
        generation_mix_primary="solar",
        announced_transmission_km=10000.0,
        grid_loss_pct=5.0,
        domestic_lpt_capacity_mva_yr=20000.0,
        horizon_years=7,
        engineering_defaults=assumptions["engineering_defaults"],
    )
    expected_total = res.copper_generation_kt + res.copper_transmission_kt + res.copper_transformers_kt
    assert pytest.approx(res.total_copper_demand_kt, abs=0.01) == expected_total
    assert res.net_primary_copper_required_kt < res.total_copper_demand_kt
    assert 0.0 <= res.lpt_capacity_deficit_ratio <= 1.0


def test_control_lag_monotonicity_under_higher_friction():
    assumptions = load_assumptions(ASSUMPTIONS_PATH)
    params = assumptions["control_lag_parameters"]

    low_friction = compute_control_lag(
        median_permitting_months=12.0,
        transformer_lead_time_months=16.0,
        base_construction_months=24.0,
        court_injunction_active=False,
        raw_budget_execution_ratio=0.95,
        electricity_cpi_yoy_pct=1.0,
        median_wage_growth_yoy_pct=4.0,
        months_to_election=36.0,
        historical_freeze_count_10yr=0,
        horizon_months=84.0,
        params=params,
    )
    high_friction = compute_control_lag(
        median_permitting_months=60.0,
        transformer_lead_time_months=48.0,
        base_construction_months=24.0,
        court_injunction_active=True,
        raw_budget_execution_ratio=0.65,
        electricity_cpi_yoy_pct=9.0,
        median_wage_growth_yoy_pct=2.0,
        months_to_election=10.0,
        historical_freeze_count_10yr=3,
        horizon_months=84.0,
        params=params,
    )
    assert high_friction.tariff_freeze_probability > low_friction.tariff_freeze_probability
    assert high_friction.expected_delay_beyond_base_months > low_friction.expected_delay_beyond_base_months
    assert high_friction.physically_realizable_share < low_friction.physically_realizable_share


def test_provenance_hashing_and_tamper_detection(tmp_path: Path):
    raw_dir = tmp_path / "raw"
    proc_dir = tmp_path / "processed"
    raw_dir.mkdir()
    proc_dir.mkdir()

    sample_pdf = raw_dir / "official_budget_2026.pdf"
    sample_pdf.write_bytes(b"%PDF-1.4\nSample official government budget record\n")
    registry = tmp_path / "sources_registry.csv"

    register_raw_file(
        registry_path=registry,
        raw_file_path=sample_pdf,
        source_id="GOV_BUDGET_2026",
        country="Testland",
        agency="Ministry of Finance",
        document_title="Annual Capital Budget 2026",
        publication_date="2026-02-01",
        url="https://example.invalid/budget2026.pdf",
    )

    pd.DataFrame([{"country": "Testland", "source_id": "GOV_BUDGET_2026"}]).to_csv(
        proc_dir / "country_targets.csv", index=False
    )
    assert verify_provenance(registry, proc_dir, raw_dir=raw_dir) == []

    sample_pdf.write_bytes(b"%PDF-1.4\nAltered content\n")
    tamper_errors = verify_provenance(registry, proc_dir, raw_dir=raw_dir)
    assert any("SHA-256 mismatch" in err for err in tamper_errors)

    pd.DataFrame([{"country": "Testland", "source_id": "UNREGISTERED_ID"}]).to_csv(
        proc_dir / "country_targets.csv", index=False
    )
    id_errors = verify_provenance(registry, proc_dir)
    assert any("unregistered source_id" in err for err in id_errors)


def test_full_end_to_end_pipeline_outputs(tmp_path: Path):
    out_data = tmp_path / "out_data"
    scores_df, scenarios_df = run_model(
        processed_dir=FIXTURES_DIR / "processed",
        assumptions_path=ASSUMPTIONS_PATH,
        output_dir=out_data,
    )
    assert len(scores_df) == 3
    assert len(scenarios_df) == 9

    scores_repeat, _ = run_model(
        processed_dir=FIXTURES_DIR / "processed",
        assumptions_path=ASSUMPTIONS_PATH,
        output_dir=out_data,
    )
    pd.testing.assert_frame_equal(scores_df.reset_index(drop=True), scores_repeat.reset_index(drop=True))

    errors = verify_model_outputs(
        registry_path=FIXTURES_DIR / "sources_registry.csv",
        processed_dir=out_data,
        require_computed_outputs=True,
    )
    assert errors == []

    xlsx_path = tmp_path / "execution_gap_model.xlsx"
    export_live_excel(
        assumptions_path=ASSUMPTIONS_PATH,
        scores_csv=out_data / "country_scores_2026_2032.csv",
        scenarios_csv=out_data / "scenario_deficits.csv",
        registry_csv=FIXTURES_DIR / "sources_registry.csv",
        output_xlsx=xlsx_path,
        global_copper_csv=out_data / "global_copper_balance_2026_2032.csv",
    )
    wb = openpyxl.load_workbook(xlsx_path, data_only=False)
    ws_scores = wb["Execution_Lag_Score"]
    assert str(ws_scores["F2"].value).startswith("=ROUND(")
    assert str(wb["Assumptions"]["B8"].value) == "=SUM(B4:B7)"

    charts_dir = tmp_path / "charts"
    chart_files = generate_all_charts(
        scores_csv=out_data / "country_scores_2026_2032.csv",
        scenarios_csv=out_data / "scenario_deficits.csv",
        output_dir=charts_dir,
    )
    assert len(chart_files) == 6
    assert all(p.exists() and p.stat().st_size > 1000 for p in chart_files)

    brief_pdf = tmp_path / "Executive_Macro_Brief_1Page.pdf"
    build_executive_brief(
        scores_csv=out_data / "country_scores_2026_2032.csv",
        triggers_csv=FIXTURES_DIR / "processed" / "policy_triggers_watchlist.csv",
        chart_png=charts_dir / "chart_01_announced_vs_realizable_gw.png",
        output_pdf=brief_pdf,
    )
    assert brief_pdf.exists()
    assert 5_000 < brief_pdf.stat().st_size < 1_000_000


def test_production_7country_outputs_and_excel_integrity():
    """Verify the real 7-country production outputs, global copper balance, outreach, and 7-tab Excel."""
    prod_dir = ROOT / "data" / "processed"
    scores_path = prod_dir / "country_scores_2026_2032.csv"
    scenarios_path = prod_dir / "scenario_deficits.csv"
    gcu_path = prod_dir / "global_copper_balance_2026_2032.csv"
    triggers_path = prod_dir / "policy_triggers_watchlist.csv"
    sens_path = prod_dir / "sensitivity_summary.csv"
    xlsx_path = ROOT / "models" / "execution_gap_model.xlsx"
    outreach_csv = ROOT / "outreach" / "outreach_tracker.csv"
    outreach_md = ROOT / "outreach" / "outreach_messages.md"
    audit_md = ROOT / "docs" / "verification_and_audit_log.md"

    errors = verify_model_outputs(
        registry_path=ROOT / "data" / "sources_registry.csv",
        processed_dir=prod_dir,
        raw_dir=ROOT / "data" / "raw",
        require_computed_outputs=True,
    )
    assert errors == []

    scores = pd.read_csv(scores_path)
    scenarios = pd.read_csv(scenarios_path)
    gcu = pd.read_csv(gcu_path)
    triggers = pd.read_csv(triggers_path)
    sens = pd.read_csv(sens_path)
    outreach = pd.read_csv(outreach_csv)

    assert len(scores) == 7
    assert len(scenarios) == 21
    assert len(gcu) == 7
    assert float(gcu["global_primary_copper_balance_kt"].sum()) < -5000.0
    assert len(triggers) == 21
    assert (sens["spearman_rho_vs_base"] >= 0.90).all()
    assert len(outreach) >= 18
    assert outreach_md.exists() and outreach_md.stat().st_size > 2_000
    assert audit_md.exists() and audit_md.stat().st_size > 2_000

    wb = openpyxl.load_workbook(xlsx_path, data_only=False)
    for expected_sheet in [
        "Assumptions",
        "Execution_Lag_Score",
        "Global_Copper_Balance",
        "Scenario_Deficits",
        "Policy_Triggers_Watchlist",
        "Sensitivity_Audit",
        "Sources_Registry",
    ]:
        assert expected_sheet in wb.sheetnames
    assert str(wb["Execution_Lag_Score"]["F2"].value).startswith("=ROUND(")
    assert str(wb["Assumptions"]["B8"].value) == "=SUM(B4:B7)"


def test_step6_and_step7_publications_and_streamlit_dashboard():
    """Verify 2-page Executive Summary, 1-page Brief, 19-page Full Report, Monthly Tracker, and Simulator."""
    import pdfplumber
    from streamlit.testing.v1 import AppTest

    charts_dir = ROOT / "outputs" / "charts"
    sum_2p_pdf = ROOT / "outputs" / "reports" / "Executive_Summary_2Page.pdf"
    brief_1p_pdf = ROOT / "outputs" / "reports" / "Executive_Macro_Brief_1Page.pdf"
    mono_pdf = ROOT / "outputs" / "reports" / "Sovereign_Grid_Copper_Execution_Gap_2026.pdf"
    mono_md = ROOT / "outputs" / "reports" / "Sovereign_Grid_Copper_Execution_Gap_2026.md"
    monthly_md = ROOT / "outputs" / "reports" / "Monthly_Trigger_and_Accuracy_Tracker.md"

    pngs = list(charts_dir.glob("*.png"))
    svgs = list(charts_dir.glob("*.svg"))
    assert len(pngs) == 6
    assert len(svgs) == 6

    with pdfplumber.open(sum_2p_pdf) as pdf:
        assert len(pdf.pages) == 2
    assert sum_2p_pdf.stat().st_size < 1_000_000

    with pdfplumber.open(brief_1p_pdf) as pdf:
        assert len(pdf.pages) == 1
    assert brief_1p_pdf.stat().st_size < 1_000_000

    with pdfplumber.open(mono_pdf) as pdf:
        assert 16 <= len(pdf.pages) <= 22
    assert mono_md.exists() and mono_md.stat().st_size > 15_000
    assert monthly_md.exists() and monthly_md.stat().st_size > 2_000

    at = AppTest.from_file(str(ROOT / "dashboard" / "app.py"), default_timeout=20)
    at.run()
    assert not at.exception
    assert len(at.metric) >= 4


def test_zero_em_dashes_in_markdown_and_csv_deliverables():
    """Ensure strict adherence to the global ban on Unicode em dashes across all text deliverables."""
    paths_to_check = [
        ROOT / "README.md",
        *list((ROOT / "docs").glob("*.md")),
        *list((ROOT / "outreach").glob("*.md")),
        *list((ROOT / "outreach").glob("*.csv")),
        *list((ROOT / "outputs" / "reports").glob("*.md")),
        *list((ROOT / "data" / "processed").glob("*.csv")),
    ]
    for p in paths_to_check:
        text = p.read_text(encoding="utf-8")
        assert "\u2014" not in text, f"Found banned em dash in {p}"
