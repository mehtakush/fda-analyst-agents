"""Extract a headerless OOS root-cause CSV drop into the data library."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys

OUTPUT_FILE = "oos_root_cause.csv"
OUTPUT_HEADER = [
    "oos_root_cause_code",
    "oos_root_cause_description",
    "responsible_team",
]


class ExtractError(Exception):
    """An error worth showing the user as one readable line."""


def default_output_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "data" / "library"


def run(input_path: Path, output_dir: Path) -> int:
    if not input_path.is_file():
        raise ExtractError(f"input file not found: {input_path}")

    rows = []
    with input_path.open(encoding="utf-8", newline="") as source:
        for row_number, row in enumerate(csv.reader(source, strict=True), start=1):
            if len(row) != len(OUTPUT_HEADER):
                raise ExtractError(
                    f"input file row {row_number} has {len(row)} fields, "
                    f"expected {len(OUTPUT_HEADER)}: {input_path}"
                )
            values = [value.strip() for value in row]
            if values[2] == "N/A":
                values[2] = ""
            rows.append(values)

    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / OUTPUT_FILE).open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output, lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
        writer.writerow(OUTPUT_HEADER)
        writer.writerows(rows)

    print(f"Input     : {input_path}")
    print(f"Output dir: {output_dir}")
    print("Written:")
    print(f"  {OUTPUT_FILE}  {len(rows)} data rows")
    print("Dropped   : 0 rows")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Extract a headerless OOS root-cause CSV drop into the data library."
    )
    parser.add_argument("--input", required=True, help="path to the source CSV drop")
    parser.add_argument(
        "--output-dir",
        help="directory for the CSV file (default: the repository's data/library)",
    )
    args = parser.parse_args(argv)
    try:
        input_path = Path(args.input).resolve()
        output_dir = Path(args.output_dir).resolve() if args.output_dir else default_output_dir()
        return run(input_path, output_dir)
    except (ExtractError, csv.Error, OSError, UnicodeError) as error:
        print(f"error: {' '.join(str(error).splitlines())}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
