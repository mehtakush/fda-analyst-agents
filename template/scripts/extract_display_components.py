"""Extract a display-to-component CSV drop into the data library.

Usage:
    python scripts/extract_display_components.py --input <path-to-csv> [--output-dir <dir>]
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from collections import Counter
from dataclasses import dataclass

OUTPUT_FILE = "display_components.csv"
SOURCE_HEADER = ["MATNR", "CNN"]
OUTPUT_HEADER = ["sap_display", "sap_component"]


class ExtractError(Exception):
    """An error worth showing the user as one readable line."""


@dataclass
class MappingStats:
    row_count: int
    display_counts: Counter[str]
    component_counts: Counter[str]
    pairs: set[tuple[str, str]]


def repository_root() -> str:
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def default_output_dir() -> str:
    return os.path.join(repository_root(), "data", "library")


def write_output(input_path: str, output_path: str) -> MappingStats:
    if not os.path.isfile(input_path):
        raise ExtractError(f"input file not found: {input_path}")

    try:
        source = open(input_path, "r", encoding="utf-8", newline="")
    except UnicodeDecodeError as error:
        raise ExtractError(f"input file is not UTF-8 text: {input_path}: {error}")
    except OSError as error:
        raise ExtractError(f"could not read input file {input_path}: {error}")

    with source:
        reader = csv.reader(source)
        try:
            header = next(reader)
        except StopIteration:
            raise ExtractError(
                f"input file must start with the header {','.join(SOURCE_HEADER)}, found (nothing): {input_path}"
            )
        if header != SOURCE_HEADER:
            found = repr(",".join(header)) if header else "(nothing)"
            raise ExtractError(
                f"input file must start with the header {','.join(SOURCE_HEADER)}, found {found}: {input_path}"
            )

        try:
            output = open(output_path, "w", encoding="utf-8", newline="")
        except OSError as error:
            raise ExtractError(f"could not write output file {output_path}: {error}")
        with output:
            writer = csv.writer(output, lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
            writer.writerow(OUTPUT_HEADER)
            row_count = 0
            display_counts: Counter[str] = Counter()
            component_counts: Counter[str] = Counter()
            pairs: set[tuple[str, str]] = set()
            for row_number, row in enumerate(reader, start=2):
                if len(row) != len(SOURCE_HEADER):
                    raise ExtractError(
                        f"input file row {row_number} has {len(row)} fields, expected {len(SOURCE_HEADER)}: {input_path}"
                    )
                values = [value.strip() for value in row]
                if not all(values):
                    raise ExtractError(f"input file row {row_number} has an empty field: {input_path}")
                writer.writerow(values)
                display, component = values
                display_counts[display] += 1
                component_counts[component] += 1
                pairs.add((display, component))
                row_count += 1
    return MappingStats(row_count, display_counts, component_counts, pairs)


def run(input_path: str, output_dir: str) -> int:
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, OUTPUT_FILE)
    stats = write_output(input_path, output_path)

    print(f"Input     : {input_path}")
    print(f"Output dir: {output_dir}")
    print("Written:")
    print(f"  {OUTPUT_FILE}  {stats.row_count} data rows")
    print(f"Distinct  : {len(stats.display_counts)} displays, {len(stats.component_counts)} components")
    print(f"Duplicate display-component pairs: {stats.row_count - len(stats.pairs)}")
    print(f"Codes appearing in both columns: {len(stats.display_counts.keys() & stats.component_counts.keys())}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Extract a display-to-component CSV drop into the data library."
    )
    parser.add_argument("--input", required=True, help="path to the source CSV drop")
    parser.add_argument(
        "--output-dir",
        default=None,
        help="directory for the CSV file (default: the repository's data/library)",
    )
    args = parser.parse_args(argv)

    input_path = os.path.abspath(args.input)
    output_dir = os.path.abspath(args.output_dir) if args.output_dir else default_output_dir()
    try:
        return run(input_path, output_dir)
    except ExtractError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    except (csv.Error, OSError, UnicodeDecodeError) as error:
        print(f"error: could not process {input_path}: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
