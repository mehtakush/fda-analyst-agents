"""Extract a merged in-scope product master and Serena hierarchy lookups.

Usage:
    python scripts/extract_product_master.py --input <serena-csv> --product-info <product-info-csv> [--output-dir <dir>]
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from collections import Counter
from dataclasses import dataclass

PRODUCTS_FILE = "products.csv"
ACG_FILE = "hierarchy_acg.csv"
CG_FILE = "hierarchy_cg.csv"
SCG_FILE = "hierarchy_scg.csv"
# SPECIAL BUY and a blank class are the only range classes left out of the master.
IN_SCOPE_CLASSES = ("CORE", "COUNTRY_SPECIFIC", "SEASONAL")
OUT_OF_SCOPE_CLASSES = ("SPECIAL BUY", "")
PRODUCT_INFO_CLASSES = {
    "CR": "CORE",
    "CS": "COUNTRY_SPECIFIC",
    "SEA": "SEASONAL",
    "SB": "SPECIAL BUY",
}
SOURCE_HEADER = [
    "",
    "DISPLAY",
    "DESCRIPTION",
    "CLASS",
    "SELLINGCLASS",
    "PRODUCTCLASS",
    "COMM_GROUP_DESC",
    "CAT_DESC",
    "CG_DESC",
    "SCG_DESC",
    "MERCH_CAT_NODE",
    "ZZ_CHK_WEIGHT",
]
PRODUCT_INFO_HEADER = [
    "MATNR",
    "DESCRIPTION",
    "ACG_NODE",
    "CG_NODE",
    "SCG_NODE",
    "ACG_DESC",
    "CG_DESC",
    "SCG_DESC",
    "PRDHA",
    "PROD_H",
    "SELLING_CLASS",
]
PRODUCTS_HEADER = [
    "sap_article",
    "description",
    "class",
    "selling_class",
    "category",
    "commodity_group",
    "sub_commodity_group",
    "scg_code",
    "catch_weight",
    "source",
]
ACG_HEADER = ["acg_code", "category"]
CG_HEADER = ["cg_code", "commodity_group", "acg_code"]
SCG_HEADER = ["scg_code", "sub_commodity_group", "cg_code"]
SELLING_CLASSES = {
    "1": "1-UltraSlow",
    "2": "2-Slow",
    "3": "3-Medium",
    "4": "4-Fast",
    "5": "5-UltraFast",
}
VALID_SERENA_SELLING_CLASSES = set(SELLING_CLASSES.values()) | {""}
STATS_START = "<!-- product-master-stats:start -->"
STATS_END = "<!-- product-master-stats:end -->"


class ExtractError(Exception):
    """An error worth showing the user as one readable line."""


@dataclass(frozen=True)
class SerenaScopedRow:
    article: str
    description: str
    range_class: str
    selling_class: str
    category: str
    commodity_group: str
    sub_commodity_group: str
    scg_code: str
    catch_weight: str


@dataclass(frozen=True)
class ProductInfoRow:
    article: str
    description: str
    scg_code: str
    category: str
    commodity_group: str
    sub_commodity_group: str
    range_class: str
    selling_class: str


@dataclass
class ExtractionStats:
    product_rows: int
    acg_rows: int
    cg_rows: int
    scg_rows: int
    source_counts: Counter[str]
    class_counts: Counter[str]
    out_of_scope_drops: Counter[str]
    lookup_exclusions: int
    empty_scg_codes: int
    demoted_articles: list[str]
    descriptions_replaced: int
    selling_classes_taken: int
    scg_codes_changed: int
    unknown_catch_weight: int
    missing_descriptions: int
    unresolved_scg_codes: int


def repository_root() -> str:
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def default_output_dir() -> str:
    return os.path.join(repository_root(), "data", "library")


def valid_scg_code(value: str) -> bool:
    return len(value) == 8 and value.isascii() and value.isdigit()


def expected_header_error(
    header: list[str], expected: list[str], input_path: str
) -> ExtractError:
    found = repr(",".join(header)) if header else "(nothing)"
    return ExtractError(
        f"input file must start with the header {','.join(expected)}, found {found}: {input_path}"
    )


def record_mapping(mapping: dict[str, tuple[str, ...]], key: str, value: tuple[str, ...], row_number: int) -> None:
    existing = mapping.get(key)
    if existing is not None and existing != value:
        raise ExtractError(
            f"input file has conflicting hierarchy mapping for {key} at row {row_number}"
        )
    mapping[key] = value


def write_lookup(path: str, header: list[str], rows) -> None:
    with open(path, "w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output, lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
        writer.writerow(header)
        writer.writerows(rows)


def open_source(input_path: str):
    if not os.path.isfile(input_path):
        raise ExtractError(f"input file not found: {input_path}")
    try:
        return open(input_path, "r", encoding="utf-8", newline="")
    except OSError as error:
        raise ExtractError(f"could not read input file {input_path}: {error}")


def read_serena(input_path: str):
    scoped_rows: list[SerenaScopedRow] = []
    all_articles: dict[str, str] = {}
    acg_mappings: dict[str, tuple[str, ...]] = {}
    cg_mappings: dict[str, tuple[str, ...]] = {}
    scg_mappings: dict[str, tuple[str, ...]] = {}
    out_of_scope_drops: Counter[str] = Counter()
    lookup_exclusions = 0
    empty_scg_codes = 0
    with open_source(input_path) as source:
        reader = csv.reader(source)
        try:
            header = next(reader)
        except StopIteration:
            raise expected_header_error([], SOURCE_HEADER, input_path)
        if header != SOURCE_HEADER:
            raise expected_header_error(header, SOURCE_HEADER, input_path)
        for row_number, row in enumerate(reader, start=2):
            if len(row) != len(SOURCE_HEADER):
                raise ExtractError(
                    f"input file row {row_number} has {len(row)} fields, expected {len(SOURCE_HEADER)}: {input_path}"
                )
            (
                _, article, description, range_class, selling_class, _, _, category,
                commodity_group, sub_commodity_group, source_scg_code, source_catch_weight,
            ) = (value.strip() for value in row)
            if article in all_articles:
                raise ExtractError(f"duplicate DISPLAY {article} in input file {input_path}")
            if selling_class not in VALID_SERENA_SELLING_CLASSES:
                raise ExtractError(
                    f"invalid SELLINGCLASS {selling_class!r} for article {article} in {input_path}"
                )
            all_articles[article] = source_catch_weight
            if category and valid_scg_code(source_scg_code):
                acg_code = source_scg_code[:4]
                cg_code = source_scg_code[:6]
                record_mapping(acg_mappings, acg_code, (category,), row_number)
                record_mapping(cg_mappings, cg_code, (commodity_group, acg_code), row_number)
                record_mapping(scg_mappings, source_scg_code, (sub_commodity_group, cg_code), row_number)
            else:
                lookup_exclusions += 1
            if range_class not in IN_SCOPE_CLASSES:
                out_of_scope_drops[range_class] += 1
                continue
            output_scg_code = source_scg_code if valid_scg_code(source_scg_code) else ""
            if not output_scg_code:
                empty_scg_codes += 1
            scoped_rows.append(SerenaScopedRow(
                article, description, range_class, selling_class,
                category if output_scg_code else "",
                commodity_group if output_scg_code else "",
                sub_commodity_group if output_scg_code else "",
                output_scg_code,
                "true" if source_catch_weight == "C" else "false",
            ))
    return (
        scoped_rows, all_articles, acg_mappings, cg_mappings, scg_mappings,
        out_of_scope_drops, lookup_exclusions, empty_scg_codes,
    )


def read_product_info(input_path: str):
    rows: list[ProductInfoRow] = []
    by_article: dict[str, ProductInfoRow] = {}
    with open_source(input_path) as source:
        reader = csv.reader(source)
        try:
            header = next(reader)
        except StopIteration:
            raise expected_header_error([], PRODUCT_INFO_HEADER, input_path)
        if header != PRODUCT_INFO_HEADER:
            raise expected_header_error(header, PRODUCT_INFO_HEADER, input_path)
        for row_number, row in enumerate(reader, start=2):
            if len(row) != len(PRODUCT_INFO_HEADER):
                raise ExtractError(
                    f"input file row {row_number} has {len(row)} fields, expected {len(PRODUCT_INFO_HEADER)}: {input_path}"
                )
            (
                article, description, _, _, scg_code, category, commodity_group,
                sub_commodity_group, _, range_class, selling_class,
            ) = (value.strip() for value in row)
            if article in by_article:
                raise ExtractError(f"duplicate MATNR {article} in input file {input_path}")
            if selling_class not in SELLING_CLASSES and selling_class != "":
                raise ExtractError(
                    f"invalid SELLING_CLASS {selling_class!r} for article {article} in {input_path}"
                )
            item = ProductInfoRow(
                article, description, scg_code, category, commodity_group,
                sub_commodity_group,
                # An unrecognised PROD_H stays as-is, so it falls out of scope rather than
                # being silently treated as CORE.
                PRODUCT_INFO_CLASSES.get(range_class, range_class),
                SELLING_CLASSES.get(selling_class, ""),
            )
            rows.append(item)
            by_article[article] = item
    return rows, by_article


def merge_products(serena_scoped, serena_articles, product_info_rows, product_info_by_article):
    output_rows = []
    source_counts: Counter[str] = Counter()
    class_counts: Counter[str] = Counter()
    demoted_articles = []
    descriptions_replaced = selling_classes_taken = scg_codes_changed = 0
    unknown_catch_weight = 0
    serena_scoped_articles = {row.article for row in serena_scoped}
    for row in serena_scoped:
        product_info = product_info_by_article.get(row.article)
        if product_info is not None and product_info.range_class not in IN_SCOPE_CLASSES:
            demoted_articles.append(row.article)
            continue
        description = row.description
        range_class = row.range_class
        selling_class = row.selling_class
        category = row.category
        commodity_group = row.commodity_group
        sub_commodity_group = row.sub_commodity_group
        scg_code = row.scg_code
        source = "serena"
        if product_info is not None:
            source = "both"
            # Product_Info is the newer drop, so its class wins where the two disagree.
            range_class = product_info.range_class
            if row.description.upper() != product_info.description.upper():
                description = product_info.description
                descriptions_replaced += 1
            if product_info.selling_class:
                selling_class = product_info.selling_class
                selling_classes_taken += 1
            if valid_scg_code(product_info.scg_code):
                category = product_info.category
                commodity_group = product_info.commodity_group
                sub_commodity_group = product_info.sub_commodity_group
                scg_code = product_info.scg_code
            if scg_code != row.scg_code:
                scg_codes_changed += 1
        source_counts[source] += 1
        class_counts[range_class] += 1
        output_rows.append([
            row.article, description, range_class, selling_class, category, commodity_group,
            sub_commodity_group, scg_code, row.catch_weight, source,
        ])
    for row in product_info_rows:
        if row.range_class not in IN_SCOPE_CLASSES or row.article in serena_scoped_articles:
            continue
        category = commodity_group = sub_commodity_group = scg_code = ""
        if valid_scg_code(row.scg_code):
            category = row.category
            commodity_group = row.commodity_group
            sub_commodity_group = row.sub_commodity_group
            scg_code = row.scg_code
        source_catch_weight = serena_articles.get(row.article)
        if source_catch_weight is None:
            catch_weight = ""
            unknown_catch_weight += 1
        else:
            catch_weight = "true" if source_catch_weight == "C" else "false"
        source_counts["product_info"] += 1
        class_counts[row.range_class] += 1
        output_rows.append([
            row.article, row.description, row.range_class, row.selling_class, category,
            commodity_group, sub_commodity_group, scg_code, catch_weight, "product_info",
        ])
    return (
        output_rows, source_counts, class_counts, demoted_articles, descriptions_replaced,
        selling_classes_taken, scg_codes_changed, unknown_catch_weight,
    )


def stats_block(stats: ExtractionStats) -> str:
    # Only what the merge knows and products.csv cannot show. Anything derivable from the
    # output file is left to be derived.
    return "\n".join([
        STATS_START,
        "<!-- Rewritten by scripts/extract_product_master.py on every default run. Do not edit by hand. -->",
        "", "| Merge decision | Articles |", "| --- | --- |",
        f"| Dropped: in Serena, moved out of scope by Product_Info | {len(stats.demoted_articles)} |",
        f"| Description replaced from Product_Info | {stats.descriptions_replaced} |",
        f"| Selling class taken from Product_Info | {stats.selling_classes_taken} |",
        STATS_END,
    ])


def update_readme_stats(stats: ExtractionStats) -> None:
    readme_path = os.path.join(repository_root(), "data", "README.md")
    try:
        with open(readme_path, "r", encoding="utf-8", newline="") as source:
            text = source.read()
        start = text.index(STATS_START)
        end = text.index(STATS_END, start) + len(STATS_END)
        with open(readme_path, "w", encoding="utf-8", newline="") as output:
            output.write(text[:start] + stats_block(stats) + text[end:])
    except (OSError, UnicodeDecodeError, ValueError) as error:
        raise ExtractError(f"could not update product-master stats in {readme_path}: {error}")


def extract(input_path: str, product_info_path: str, output_dir: str) -> ExtractionStats:
    try:
        (
            serena_scoped, serena_articles, acg_mappings, cg_mappings, scg_mappings,
            out_of_scope_drops, lookup_exclusions, empty_scg_codes,
        ) = read_serena(input_path)
    except UnicodeDecodeError as error:
        raise ExtractError(f"input file is not UTF-8 text: {input_path}: {error}")
    try:
        product_info_rows, product_info_by_article = read_product_info(product_info_path)
    except UnicodeDecodeError as error:
        raise ExtractError(f"input file is not UTF-8 text: {product_info_path}: {error}")
    merged = merge_products(
        serena_scoped, serena_articles, product_info_rows, product_info_by_article
    )
    product_rows, source_counts, class_counts, demoted_articles = merged[:4]
    os.makedirs(output_dir, exist_ok=True)
    try:
        write_lookup(os.path.join(output_dir, PRODUCTS_FILE), PRODUCTS_HEADER, product_rows)
        write_lookup(os.path.join(output_dir, ACG_FILE), ACG_HEADER,
                     [(code, values[0]) for code, values in sorted(acg_mappings.items())])
        write_lookup(os.path.join(output_dir, CG_FILE), CG_HEADER,
                     [(code, values[0], values[1]) for code, values in sorted(cg_mappings.items())])
        write_lookup(os.path.join(output_dir, SCG_FILE), SCG_HEADER,
                     [(code, values[0], values[1]) for code, values in sorted(scg_mappings.items())])
    except OSError as error:
        raise ExtractError(f"could not write output files in {output_dir}: {error}")
    return ExtractionStats(
        len(product_rows), len(acg_mappings), len(cg_mappings), len(scg_mappings),
        source_counts, class_counts, out_of_scope_drops, lookup_exclusions,
        empty_scg_codes, demoted_articles,
        merged[4], merged[5], merged[6], merged[7],
        sum(not row[1] for row in product_rows),
        sum(not row[7] for row in product_rows),
    )


def run(input_path: str, product_info_path: str, output_dir: str, default_output: bool) -> int:
    stats = extract(input_path, product_info_path, output_dir)
    if default_output:
        update_readme_stats(stats)
    print(f"Serena input      : {input_path}")
    print(f"Product info input: {product_info_path}")
    print(f"Output dir        : {output_dir}")
    print("Written:")
    print(f"  {PRODUCTS_FILE}  {stats.product_rows} data rows")
    print(f"  {ACG_FILE}  {stats.acg_rows} data rows")
    print(f"  {CG_FILE}  {stats.cg_rows} data rows")
    print(f"  {SCG_FILE}  {stats.scg_rows} data rows")
    print("Sources:")
    print(f"  both          {stats.source_counts['both']}")
    print(f"  serena        {stats.source_counts['serena']}")
    print(f"  product_info  {stats.source_counts['product_info']}")
    print("Range classes in the master:")
    for name in IN_SCOPE_CLASSES:
        print(f"  {name:<17} {stats.class_counts[name]}")
    print(f"Out-of-scope articles dropped at merge: {len(stats.demoted_articles)} ({', '.join(stats.demoted_articles)})")
    print(f"Descriptions replaced from Product_Info: {stats.descriptions_replaced}")
    print(f"Selling classes taken from Product_Info: {stats.selling_classes_taken}")
    print(f"SCG codes changed from Product_Info: {stats.scg_codes_changed}")
    print(f"Rows with unknown catch_weight: {stats.unknown_catch_weight}")
    print(f"Rows with missing description: {stats.missing_descriptions}")
    print(f"Rows with unresolved scg_code: {stats.unresolved_scg_codes}")
    print("Out-of-scope drops from Serena:")
    for name in OUT_OF_SCOPE_CLASSES:
        print(f"  {name or 'no class':<17} {stats.out_of_scope_drops[name]}")
    print(f"Lookup exclusions: {stats.lookup_exclusions}")
    print(f"In-scope Serena rows with empty scg_code: {stats.empty_scg_codes}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Extract a merged in-scope product master and Serena hierarchy lookups."
    )
    parser.add_argument("--input", required=True, help="path to Serena's source CSV drop")
    parser.add_argument("--product-info", required=True, help="path to the Product_Info CSV drop")
    parser.add_argument(
        "--output-dir",
        default=None,
        help="directory for generated CSV files (default: the repository's data/library)",
    )
    args = parser.parse_args(argv)

    input_path = os.path.abspath(args.input)
    product_info_path = os.path.abspath(args.product_info)
    output_dir = os.path.abspath(args.output_dir) if args.output_dir else default_output_dir()
    try:
        return run(input_path, product_info_path, output_dir, args.output_dir is None)
    except ExtractError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    except (csv.Error, OSError, UnicodeDecodeError) as error:
        print(f"error: could not process input files: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
