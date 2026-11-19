"""Automated verification gate for provenance, bounds, and model output integrity."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from models.provenance import verify_provenance


def verify_model_outputs(
    registry_path: Path,
    processed_dir: Path,
    raw_dir: Path | None = None,
    require_computed_outputs: bool = False,
) -> list[str]:
    """Run all automated integrity checks and return a list of failure messages."""
    errors = verify_provenance(registry_path, processed_dir, raw_dir=raw_dir)

    scores_path = processed_dir / "country_scores_2026_2032.csv"
    scenarios_path = processed_dir / "scenario_deficits.csv"

    if require_computed_outputs:
        if not scores_path.exists():
            errors.append(f"Missing computed scores table: {scores_path}")
        if not scenarios_path.exists():
            errors.append(f"Missing computed scenario table: {scenarios_path}")

    if scores_path.exists():
        scores = pd.read_csv(scores_path)
        if scores.isna().any().any():
            errors.append("country_scores_2026_2032.csv contains NaN values.")
        for col in ["P_phys", "G_reg", "F_budget", "S_social", "execution_lag_score"]:
            if col in scores.columns and ((scores[col] < 0.0) | (scores[col] > 100.0)).any():
                errors.append(f"Score column {col} has values outside [0, 100].")
        if (scores["physically_realizable_gw_base"] > scores["announced_new_gw"] + 1e-6).any():
            errors.append("Physically realizable GW exceeds announced GW.")
        if not (
            (scores["realizable_gw_p10"] <= scores["realizable_gw_p50"] + 1e-6).all()
            and (scores["realizable_gw_p50"] <= scores["realizable_gw_p90"] + 1e-6).all()
        ):
            errors.append("Monte Carlo percentiles violate monotonic order (P10 <= P50 <= P90).")

    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify data provenance and model output integrity.")
    parser.add_argument("--registry", type=Path, default=Path("data/sources_registry.csv"))
    parser.add_argument("--processed-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--require-outputs", action="store_true")
    args = parser.parse_args()

    errors = verify_model_outputs(
        args.registry,
        args.processed_dir,
        raw_dir=args.raw_dir,
        require_computed_outputs=args.require_outputs,
    )
    if errors:
        print("VERIFICATION FAILED:")
        for err in errors:
            print(f" - {err}")
        sys.exit(1)
    print("VERIFICATION PASSED: All provenance and mathematical bounds checks succeeded.")


if __name__ == "__main__":
    main()
