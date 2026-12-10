"""Flatten the DIF knowledge file into the CSV data library under data/library.

The maintained master is data/manual/dif_knowledge.json.

Usage:
    python scripts/extract_dif_knowledge.py --input data/manual/dif_knowledge.json [--output-dir <dir>]
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys

SCHEMA_VERSION = "1.0"

TOP_LEVEL_KEYS = [
    "schema_version",
    "generated_on",
    "sources",
    "location_sets",
    "product_sets",
    "difs",
    "records",
]

RECORDS_FILE = "dif_records.csv"
RECORD_DAYS_FILE = "dif_record_days.csv"
CATALOGUE_FILE = "dif_catalogue.csv"
LOCATION_SETS_FILE = "dif_location_sets.csv"
PRODUCT_SETS_FILE = "dif_product_sets.csv"
CARVE_OUT_STORES_FILE = "dif_carve_out_stores.csv"
CARVE_OUT_PRODUCTS_FILE = "dif_carve_out_products.csv"

RECORDS_HEADER = [
    "record_id",
    "event",
    "year",
    "window_start",
    "window_end",
    "location_set",
    "location_level",
    "product_set",
    "product_level",
]
RECORD_DAYS_HEADER = ["record_id", "date", "dif", "carve_out_blocks"]
CATALOGUE_HEADER = ["dif", "event_group", "day_index", "segment", "term_pair"]
LOCATION_SETS_HEADER = ["location_set", "level", "member"]
PRODUCT_SETS_HEADER = ["product_set", "level", "code"]
CARVE_OUT_STORES_HEADER = ["record_id", "date", "block", "store"]
CARVE_OUT_PRODUCTS_HEADER = ["record_id", "date", "block", "product"]

# Level -> the key listing its members. `None` means the level has no member list and
# contributes exactly one row with an empty member.
LOCATION_MEMBER_KEYS = {"national": None, "state": "states", "store": "stores"}
PRODUCT_MEMBER_KEYS = {"all": None, "ACG": "codes", "SCG": "codes"}

START_MARKER = "<!-- dif-stats:start -->"
END_MARKER = "<!-- dif-stats:end -->"


class ExtractError(Exception):
    """An error worth showing the user as one readable line."""


def repository_root() -> str:
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def default_output_dir() -> str:
    return os.path.join(repository_root(), "data", "library")


def catalogue_path() -> str:
    return os.path.join(repository_root(), "data", "README.md")


def display_path(path: str) -> str:
    """The path as it reads in documentation: repository-relative where it can be."""
    try:
        relative = os.path.relpath(path, repository_root())
    except ValueError:  # a different drive on Windows
        return path
    if relative.startswith(".."):
        return path
    return relative.replace(os.sep, "/")


def write_csv(path: str, header: list[str], rows: list[list]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
        writer.writerow(header)
        writer.writerows(rows)


def load_drop(input_path: str) -> dict:
    """Read and vet the knowledge file. Everything that can be wrong with it is caught here."""
    if not os.path.isfile(input_path):
        raise ExtractError(f"input file not found: {input_path}")

    try:
        with open(input_path, encoding="utf-8") as handle:
            data = json.load(handle)
    except UnicodeDecodeError as error:
        raise ExtractError(f"{input_path} is not UTF-8 text: {error}")
    except json.JSONDecodeError as error:
        raise ExtractError(f"could not read {input_path} as JSON: {error}")

    if not isinstance(data, dict):
        raise ExtractError(f"{input_path} holds {type(data).__name__}, expected a JSON object")

    if "schema_version" not in data:
        raise ExtractError(f"{input_path} is missing the top-level key: schema_version")

    version = data["schema_version"]
    if version != SCHEMA_VERSION:
        raise ExtractError(
            f"unsupported schema_version {version!r} in {input_path}: this script only "
            f"understands {SCHEMA_VERSION!r}, so extend it and data/README.md by hand first"
        )

    missing = [key for key in TOP_LEVEL_KEYS if key not in data]
    if missing:
        raise ExtractError(
            f"{input_path} is missing the top-level key(s): {', '.join(missing)}"
        )
    return data


def build_sets(sets: dict, member_keys: dict, kind: str) -> list[list]:
    """One row per member, or a single empty-member row for a level that lists none."""
    rows: list[list] = []
    for key, info in sets.items():
        level = info.get("level")
        if level not in member_keys:
            raise ExtractError(f"{kind} set {key} has an unknown level: {level!r}")
        member_key = member_keys[level]
        if member_key is None:
            rows.append([key, level, ""])
            continue
        for member in info.get(member_key, []):
            rows.append([key, level, member])
    return rows


def build_records(data: dict) -> list[list]:
    location_levels = {key: info.get("level", "") for key, info in data["location_sets"].items()}
    product_levels = {key: info.get("level", "") for key, info in data["product_sets"].items()}

    rows: list[list] = []
    for record in data["records"]:
        record_id = record["id"]
        location_set = record["locations"]
        product_set = record["products"]
        if location_set not in location_levels:
            raise ExtractError(
                f"record {record_id} references an unknown location set: {location_set}"
            )
        if product_set not in product_levels:
            raise ExtractError(
                f"record {record_id} references an unknown product set: {product_set}"
            )
        window = record["window"]
        rows.append(
            [
                record_id,
                record["event"],
                record["year"],
                window[0],
                window[1],
                location_set,
                location_levels[location_set],
                product_set,
                product_levels[product_set],
            ]
        )
    return rows


def build_days(data: dict) -> tuple[list[list], list[list], list[list]]:
    """The day rows plus the two carve-out files, all in the order the JSON presents them."""
    day_rows: list[list] = []
    store_rows: list[list] = []
    product_rows: list[list] = []

    for record in data["records"]:
        record_id = record["id"]
        for day in record["days"]:
            date = day["date"]
            blocks = day.get("not_applied", [])
            day_rows.append([record_id, date, day["dif"], len(blocks)])
            for block_index, block in enumerate(blocks, start=1):
                for store in block.get("stores", []):
                    store_rows.append([record_id, date, block_index, store])
                for product in block.get("products", []):
                    product_rows.append([record_id, date, block_index, product])
    return day_rows, store_rows, product_rows


def build_catalogue(difs: dict) -> list[list]:
    rows: list[list] = []
    for dif, info in difs.items():
        rows.append(
            [
                dif,
                info.get("event_group", ""),
                info.get("day_index", ""),
                info.get("segment", ""),
                info.get("term_pair", ""),
            ]
        )
    return rows


def stats_block(data: dict, input_path: str, written: list[tuple[str, int]], dates: list[str]) -> list[str]:
    """What the knowledge file declares about itself. Figures derivable from the CSVs are left out."""
    lines = [
        "<!-- Rewritten by scripts/extract_dif_knowledge.py on every default run. Do not edit by hand. -->",
        "",
        "| Field | Value |",
        "| --- | --- |",
        f"| `schema_version` | `{data['schema_version']}` |",
        f"| `generated_on` | `{data['generated_on']}` |",
        f"| Source file | `{display_path(input_path)}` |",
        "",
    ]

    # The declared source paths point into the archived producing project, or at upload files
    # that are deleted once uploaded, so only their shape is worth carrying.
    sources = data["sources"]
    source_rows = sum(int(source.get("rows", 0) or 0) for source in sources.values())
    groups = sorted({name.split("_")[0] for name in sources})
    lines.append(
        f"Built from {len(sources)} declared inputs in {len(groups)} groups "
        f"({', '.join(groups)}), contributing {source_rows} source rows. The declared"
    )
    lines.append("paths are provenance only; nothing reads them.")
    return lines


def update_stats_block(path: str, lines: list[str]) -> tuple[bool, str]:
    """Replace what sits between the markers. A documentation problem is a warning, never a failure."""
    if not os.path.isfile(path):
        return False, f"{display_path(path)} not found, so the stats block was not updated"

    with open(path, encoding="utf-8", newline="") as handle:
        text = handle.read()

    for marker in (START_MARKER, END_MARKER):
        seen = text.count(marker)
        if seen != 1:
            return False, (
                f"{display_path(path)} holds {seen} {marker} marker lines, expected exactly 1, "
                "so the stats block was not updated"
            )

    start = text.index(START_MARKER)
    end = text.index(END_MARKER)
    body_start = text.find("\n", start) + 1
    if start > end or body_start == 0 or body_start > end:
        return False, (
            f"{display_path(path)} has the {START_MARKER} and {END_MARKER} marker lines out of "
            "order, so the stats block was not updated"
        )

    body_end = text.rfind("\n", 0, end) + 1
    updated = text[:body_start] + "".join(f"{line}\n" for line in lines) + text[body_end:]
    if updated != text:
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(updated)
    return True, f"rewrote the dif-stats block in {display_path(path)}"


def run(input_path: str, output_dir: str) -> int:
    data = load_drop(input_path)

    record_rows = build_records(data)
    day_rows, carve_out_store_rows, carve_out_product_rows = build_days(data)
    catalogue_rows = build_catalogue(data["difs"])
    location_rows = build_sets(data["location_sets"], LOCATION_MEMBER_KEYS, "location")
    product_rows = build_sets(data["product_sets"], PRODUCT_MEMBER_KEYS, "product")

    outputs = [
        (RECORDS_FILE, RECORDS_HEADER, record_rows),
        (RECORD_DAYS_FILE, RECORD_DAYS_HEADER, day_rows),
        (CATALOGUE_FILE, CATALOGUE_HEADER, catalogue_rows),
        (LOCATION_SETS_FILE, LOCATION_SETS_HEADER, location_rows),
        (PRODUCT_SETS_FILE, PRODUCT_SETS_HEADER, product_rows),
        (CARVE_OUT_STORES_FILE, CARVE_OUT_STORES_HEADER, carve_out_store_rows),
        (CARVE_OUT_PRODUCTS_FILE, CARVE_OUT_PRODUCTS_HEADER, carve_out_product_rows),
    ]

    os.makedirs(output_dir, exist_ok=True)
    written: list[tuple[str, int]] = []
    for name, header, rows in outputs:
        write_csv(os.path.join(output_dir, name), header, rows)
        written.append((name, len(rows)))

    width = max(len(name) for name, _ in written)
    print(f"Input     : {input_path}")
    print(f"Output dir: {output_dir}")
    print(f"Schema    : schema_version {data['schema_version']}, generated_on {data['generated_on']}")
    print("Written:")
    for name, count in written:
        print(f"  {name.ljust(width)}  {count} data rows")
    print(f"Total: {len(written)} files, {sum(count for _, count in written)} data rows")

    is_default = os.path.normcase(os.path.abspath(output_dir)) == os.path.normcase(
        default_output_dir()
    )
    if not is_default:
        print(
            "Stats block: skipped, because --output-dir is not the default "
            f"{display_path(default_output_dir())}"
        )
        return 0

    dates = [row[1] for row in day_rows]
    ok, message = update_stats_block(catalogue_path(), stats_block(data, input_path, written, dates))
    print(f"Stats block: {message}")
    if not ok:
        print(f"warning: {message}", file=sys.stderr)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Flatten the DIF knowledge file into the data/library CSV set."
    )
    parser.add_argument(
        "--input",
        required=True,
        help="path to the knowledge JSON; the maintained master is data/manual/dif_knowledge.json",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="directory for the CSV files (default: the repository's data/library)",
    )
    args = parser.parse_args(argv)

    input_path = os.path.abspath(args.input)
    output_dir = os.path.abspath(args.output_dir) if args.output_dir else default_output_dir()

    try:
        return run(input_path, output_dir)
    except ExtractError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    except (KeyError, IndexError, TypeError, AttributeError) as error:
        print(
            f"error: unexpected structure in {input_path}: "
            f"{type(error).__name__}: {error}",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
