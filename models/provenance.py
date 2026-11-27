"""Cryptographic provenance and primary-source verification utilities.

Every primary PDF or dataset stored in data/raw/ can be hashed (SHA-256) and
logged in data/sources_registry.csv. All processed tables must reference valid
source_id keys present in the registry.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable
from pathlib import Path

import pandas as pd

REGISTRY_REQUIRED_COLUMNS = [
    "source_id",
    "country",
    "agency",
    "document_title",
    "publication_date",
    "url",
    "local_pdf_filename",
    "sha256_hash",
    "verification_status",
]


def compute_sha256(file_path: Path) -> str:
    """Return the hex SHA-256 digest for a local file."""
    hasher = hashlib.sha256()
    with file_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def register_raw_file(
    registry_path: Path,
    raw_file_path: Path,
    source_id: str,
    country: str,
    agency: str,
    document_title: str,
    publication_date: str,
    url: str,
    notes: str = "",
) -> dict[str, str]:
    """Hash a raw primary document and append or update its entry in sources_registry.csv."""
    if not raw_file_path.exists():
        raise FileNotFoundError(f"Raw file not found: {raw_file_path}")

    digest = compute_sha256(raw_file_path)
    record = {
        "source_id": source_id.strip(),
        "country": country.strip(),
        "agency": agency.strip(),
        "document_title": document_title.strip(),
        "publication_date": publication_date.strip(),
        "url": url.strip(),
        "local_pdf_filename": raw_file_path.name,
        "sha256_hash": digest,
        "verification_status": "VERIFIED_LOCAL_HASH",
        "notes": notes.strip(),
    }

    if registry_path.exists():
        df = pd.read_csv(registry_path, dtype=str).fillna("")
    else:
        df = pd.DataFrame(columns=list(record.keys()))

    df = df[df["source_id"] != record["source_id"]]
    df = pd.concat([df, pd.DataFrame([record])], ignore_index=True)
    df.to_csv(registry_path, index=False)
    return record


def verify_provenance(
    registry_path: Path,
    processed_dir: Path,
    raw_dir: Path | None = None,
    ignore_files: Iterable[str] = (
        "country_scores_2026_2032.csv",
        "scenario_deficits.csv",
        "sensitivity_summary.csv",
        "policy_triggers_watchlist.csv",
        "global_copper_balance_2026_2032.csv",
    ),
) -> list[str]:
    """Verify source_id integrity across all processed CSV tables and local file hashes.

    Returns a list of error strings. An empty list means all provenance checks passed.
    """
    errors: list[str] = []

    if not registry_path.exists():
        return [f"Missing sources registry: {registry_path}"]

    reg = pd.read_csv(registry_path, dtype=str).fillna("")
    missing_cols = [c for c in REGISTRY_REQUIRED_COLUMNS if c not in reg.columns]
    if missing_cols:
        errors.append(f"Registry missing required columns: {missing_cols}")
        return errors

    if reg["source_id"].duplicated().any():
        dupes = reg.loc[reg["source_id"].duplicated(), "source_id"].tolist()
        errors.append(f"Duplicate source_id entries in registry: {dupes}")

    valid_ids = set(reg["source_id"].str.strip()) - {""}

    # Verify hashes for any locally stored raw files listed in the registry
    if raw_dir is not None and raw_dir.exists():
        raw_lookup = {p.name: p for p in raw_dir.rglob("*") if p.is_file()}
        for _, row in reg.iterrows():
            fname = str(row["local_pdf_filename"]).strip()
            expected_hash = str(row["sha256_hash"]).strip()
            if fname and expected_hash:
                if fname not in raw_lookup:
                    errors.append(
                        f"Source {row['source_id']} references missing local file: {fname}"
                    )
                else:
                    actual_hash = compute_sha256(raw_lookup[fname])
                    if actual_hash != expected_hash:
                        errors.append(
                            f"SHA-256 mismatch for {row['source_id']} ({fname}): "
                            f"expected {expected_hash[:12]}, got {actual_hash[:12]}"
                        )

    # Verify every processed CSV containing a source_id column references registered sources
    ignored = set(ignore_files)
    if processed_dir.exists():
        for csv_path in sorted(processed_dir.glob("*.csv")):
            if csv_path.name in ignored:
                continue
            table = pd.read_csv(csv_path, dtype=str).fillna("")
            if table.empty or "source_id" not in table.columns:
                continue
            referenced = set(table["source_id"].str.strip())
            if "" in referenced:
                errors.append(f"{csv_path.name} contains rows with empty source_id")
            unknown = sorted((referenced - {""}) - valid_ids)
            if unknown:
                errors.append(
                    f"{csv_path.name} references unregistered source_id values: {unknown}"
                )

    return errors
