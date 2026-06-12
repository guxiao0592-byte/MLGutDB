import argparse
import json
from pathlib import Path

from integration import rebuild_integrated_database


def main() -> None:
    parser = argparse.ArgumentParser(description="Rebuild curated taxonomy, sequence-db, and food-use integration tables.")
    parser.add_argument(
        "--database",
        default=str(Path(__file__).resolve().parent / "data" / "mlgut.db"),
        help="Path to the SQLite database.",
    )
    parser.add_argument(
        "--force-download-qps",
        action="store_true",
        help="Redownload the latest EFSA QPS workbook before rebuilding.",
    )
    args = parser.parse_args()

    summary = rebuild_integrated_database(
        args.database,
        force_download_qps=args.force_download_qps,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
