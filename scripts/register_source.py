"""CLI utility to hash a raw primary document and log it in data/sources_registry.csv."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from models.provenance import register_raw_file


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute SHA-256 hash of a raw source file and record it in sources_registry.csv."
    )
    parser.add_argument("--file", type=Path, required=True, help="Path to local raw PDF or CSV.")
    parser.add_argument("--source-id", required=True, help="Unique identifier, e.g. US_FERC_2026_01.")
    parser.add_argument("--country", required=True, help="Country name or Global.")
    parser.add_argument("--agency", required=True, help="Issuing ministry, regulator, or agency.")
    parser.add_argument("--title", required=True, help="Official document title.")
    parser.add_argument("--date", required=True, help="Publication date in YYYY-MM-DD format.")
    parser.add_argument("--url", required=True, help="Official source URL.")
    parser.add_argument("--notes", default="", help="Optional verification notes.")
    parser.add_argument(
        "--registry",
        type=Path,
        default=Path("data/sources_registry.csv"),
        help="Path to sources_registry.csv.",
    )
    args = parser.parse_args()

    rec = register_raw_file(
        registry_path=args.registry,
        raw_file_path=args.file,
        source_id=args.source_id,
        country=args.country,
        agency=args.agency,
        document_title=args.title,
        publication_date=args.date,
        url=args.url,
        notes=args.notes,
    )
    print(f"Registered {rec['source_id']} | SHA-256: {rec['sha256_hash'][:16]}...")


if __name__ == "__main__":
    main()
