"""Extract the Active listings workbook into the CSV data library under data/library.

Usage:
    python scripts/extract_listings.py --input <path-to-xlsx> [--output-dir <dir>]
                                       [--overrides <csv>]
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import sys
import warnings

# Harmless and noisy; it would otherwise break up the run summary.
warnings.filterwarnings("ignore", message="Slicer.*", category=UserWarning)

import openpyxl  # noqa: E402  (import follows the warning filter on purpose)

BLANK_SENTINEL = "(blank)"

STORE_SHEET = "Store List"
STORE_HEADER_ROW = 1
STORE_COLUMNS = [
    ("REGION", "region"),
    ("STORE", "store"),
    ("STATE", "state"),
    ("SUBURB", "suburb"),
]

LISTING_SHEET = "Listing with Selling Class"
LISTING_HEADER_ROW = 3
LISTING_COLUMNS = [
    ("REGION", "region"),
    ("SAP_DISPLAY", "sap_display"),
    ("DESCRIPTION", "description"),
    ("CLASS", "class"),
    ("SELLINGCLASS", "selling_class"),
    ("ARTICLE_STATUS", "article_status"),
    ("RP_TYPE", "rp_type"),
    ("DC Status", "dc_status"),
    ("Store Status", "store_status"),
    ("CATEGORY", "category"),
    ("Order Area ID", "order_area_id"),
    ("Order Area Desc", "order_area_desc"),
    ("Commodity Group", "commodity_group"),
    ("Sub-Commodity Group", "sub_commodity_group"),
]

REGION_PATTERN = re.compile(r"[A-Za-z0-9_-]+")

OVERRIDE_HEADER = ["store", "state", "suburb"]
OVERRIDE_COLUMNS = [(2, "state"), (3, "suburb")]


class ExtractError(Exception):
    """An error worth showing the user as one readable line."""


def clean(value) -> str:
    """Normalise one cell: integers lose their decimal point, `(blank)` becomes empty."""
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    text = str(value).strip()
    return "" if text == BLANK_SENTINEL else text


def read_sheet(workbook, sheet_name: str, header_row: int, columns) -> list[list[str]]:
    """Read one sheet into cleaned rows with `REGION` forward-filled downwards."""
    if sheet_name not in workbook.sheetnames:
        raise ExtractError(f"sheet {sheet_name!r} not found in the workbook")

    raw_rows = list(workbook[sheet_name].iter_rows(values_only=True))
    if len(raw_rows) < header_row:
        raise ExtractError(f"sheet {sheet_name!r} has no header on row {header_row}")

    header = [clean(cell) for cell in raw_rows[header_row - 1]]
    positions = []
    for source_name, _ in columns:
        if source_name not in header:
            raise ExtractError(
                f"sheet {sheet_name!r} is missing the column {source_name!r}"
            )
        positions.append(header.index(source_name))

    rows: list[list[str]] = []
    region = ""
    for raw in raw_rows[header_row:]:
        values = [clean(raw[i]) if i < len(raw) else "" for i in positions]
        if not any(values):
            continue
        if values[0]:
            region = values[0]
        elif not region:
            raise ExtractError(
                f"sheet {sheet_name!r} starts with an empty REGION, nothing to fill down"
            )
        values[0] = region
        rows.append(values)
    return rows


def write_csv(path: str, header: list[str], rows: list[list[str]]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
        writer.writerow(header)
        writer.writerows(rows)


def read_overrides(path: str) -> dict[str, dict[str, str]] | None:
    """Read the hand-maintained store overrides. `None` means the file is not there."""
    if not os.path.isfile(path):
        return None

    try:
        # utf-8-sig: the file is hand-maintained, and Excel and PowerShell both add a BOM.
        with open(path, encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.reader(handle))
    except UnicodeDecodeError:
        raise ExtractError(f"overrides file is not UTF-8 text: {path}")

    # Compared exactly: a header differing by whitespace or case is a different header.
    header = rows[0] if rows else []
    if header != OVERRIDE_HEADER:
        # Quoted: a header that differs only by whitespace is otherwise unreadable here.
        found = repr(",".join(header)) if header else "(nothing)"
        raise ExtractError(
            f"overrides file must start with the header {','.join(OVERRIDE_HEADER)}, "
            f"found {found}: {path}"
        )

    overrides: dict[str, dict[str, str]] = {}
    for number, row in enumerate(rows[1:], start=2):
        if not any(cell.strip() for cell in row):
            continue
        if len(row) != len(OVERRIDE_HEADER):
            raise ExtractError(
                f"overrides file row {number} has {len(row)} fields, expected "
                f"{len(OVERRIDE_HEADER)}: {path}"
            )
        store, state, suburb = (cell.strip() for cell in row)
        if not store:
            continue
        if store in overrides:
            raise ExtractError(
                f"overrides file lists store {store} more than once, on row {number}: {path}"
            )
        overrides[store] = {"state": state, "suburb": suburb}
    return overrides


def apply_overrides(stores: list[list[str]], overrides: dict[str, dict[str, str]]) -> None:
    """Fill empty state/suburb from the overrides. The workbook wins wherever it has a value."""
    for row in stores:
        supplied = overrides.get(row[1])
        if supplied is None:
            continue
        for index, name in OVERRIDE_COLUMNS:
            if not row[index] and supplied[name]:
                row[index] = supplied[name]


def default_output_dir() -> str:
    return os.path.join(repository_root(), "data", "library")


def default_overrides_path() -> str:
    return os.path.join(repository_root(), "data", "manual", "store_overrides.csv")


def repository_root() -> str:
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(input_path: str, output_dir: str, overrides_path: str) -> int:
    if not os.path.isfile(input_path):
        raise ExtractError(f"input workbook not found: {input_path}")

    overrides = read_overrides(overrides_path)

    try:
        workbook = openpyxl.load_workbook(input_path, data_only=True, read_only=True)
    except Exception as error:
        raise ExtractError(f"could not read {input_path} as an xlsx workbook: {error}")

    try:
        stores = read_sheet(workbook, STORE_SHEET, STORE_HEADER_ROW, STORE_COLUMNS)
        listings = read_sheet(workbook, LISTING_SHEET, LISTING_HEADER_ROW, LISTING_COLUMNS)
    finally:
        workbook.close()

    if overrides:
        apply_overrides(stores, overrides)

    kept = [row for row in listings if row[1]]
    dropped = len(listings) - len(kept)

    by_region: dict[str, list[list[str]]] = {}
    for row in kept:
        if not REGION_PATTERN.fullmatch(row[0]):
            raise ExtractError(f"unusable region value in the listing sheet: {row[0]!r}")
        by_region.setdefault(row[0], []).append(row)

    os.makedirs(output_dir, exist_ok=True)

    written: list[tuple[str, int]] = []
    store_header = [name for _, name in STORE_COLUMNS]
    write_csv(os.path.join(output_dir, "stores.csv"), store_header, stores)
    written.append(("stores.csv", len(stores)))

    listing_header = [name for _, name in LISTING_COLUMNS]
    for region in sorted(by_region):
        name = f"listings_{region}.csv"
        write_csv(os.path.join(output_dir, name), listing_header, by_region[region])
        written.append((name, len(by_region[region])))

    width = max(len(name) for name, _ in written)
    found = "" if overrides is not None else " (not found)"
    print(f"Input     : {input_path}")
    print(f"Output dir: {output_dir}")
    print(f"Overrides : {overrides_path}{found}")
    print(f"Dropped   : {dropped} partial listing rows with an empty SAP_DISPLAY")
    print("Written:")
    for name, count in written:
        print(f"  {name.ljust(width)}  {count} data rows")
    print(f"Total: {len(written)} files, {sum(count for _, count in written)} data rows")

    blanks = [row for row in stores if not row[2] or not row[3]]
    if blanks:
        print(f"Store blanks: {len(blanks)} stores still empty in state or suburb")
        for row in blanks:
            print(f"  {row[0]}  {row[1]}")
    else:
        print("Store blanks: none")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Extract the Active listings workbook into the data/library CSV set."
    )
    parser.add_argument("--input", required=True, help="path to the source .xlsx workbook")
    parser.add_argument(
        "--output-dir",
        default=None,
        help="directory for the CSV files (default: the repository's data/library)",
    )
    parser.add_argument(
        "--overrides",
        default=None,
        help=(
            "CSV of hand-maintained store values, header store,state,suburb "
            "(default: the repository's data/manual/store_overrides.csv)"
        ),
    )
    args = parser.parse_args(argv)

    input_path = os.path.abspath(args.input)
    output_dir = os.path.abspath(args.output_dir) if args.output_dir else default_output_dir()
    overrides_path = (
        os.path.abspath(args.overrides) if args.overrides else default_overrides_path()
    )

    try:
        return run(input_path, output_dir, overrides_path)
    except ExtractError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
