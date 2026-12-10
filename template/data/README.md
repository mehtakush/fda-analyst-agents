# Data Library

Generated CSV datasets in five families: **listings**, **display-component**, **DIF**,
**product-master** and **OOS root-cause**. Each has exactly one extraction script, named in
§Provenance and regeneration. Never edit a file in `library/` by hand: change the script,
its source or `manual/store_overrides.csv`, and re-run the script that owns the file.

This file covers structure — schema, provenance, and the quirks each extraction absorbs.
For what the values mean to the business, see
[business-context](../.github/instructions/business-context.instructions.md); for the rules
every dataset and script follows, see
[workspace data conventions](../.github/instructions/workspace-data-conventions.instructions.md).

## Layout

| Path | Contents |
| --- | --- |
| `library/` | Generated CSVs. Overwritten in place on every run. |
| `manual/` | Inputs kept in the workspace, never generated: `store_overrides.csv` (hand-maintained), the DIF knowledge master `dif_knowledge.json` (changed only by a patch task), and `dif_original_state_upload_stores.csv` (a fixed historical record nobody edits — see §DIF event knowledge). |

Source drops are **not** stored in the workspace. Each regeneration reads its drop from
wherever it is supplied, through the script's `--input`. The five families share `library/`
and nothing else: no script reads or writes another family's files.

## Datasets

No row counts or composition figures are listed in this file. They change with every drop
and are one `csv` read away. The two stats blocks below carry only what a run knows and the
CSVs cannot show.

| File | Contents |
| --- | --- |
| `library/stores.csv` | Every store, with its region, state and suburb. |
| `library/listings_GR01.csv` … `listings_GR08.csv` | Active article listings, one file per region. |
| `library/display_components.csv` | Display-to-component SAP code mapping. |
| `library/products.csv` | In-scope product master, merged from both product drops. `CORE`, `COUNTRY_SPECIFIC` and `SEASONAL`; no `SPECIAL BUY`. |
| `library/hierarchy_acg.csv`, `_cg.csv`, `_scg.csv` | Authoritative code-to-text mapping for each hierarchy level. |
| `library/dif_*.csv` | Seven files flattening the DIF knowledge master — see §DIF event knowledge. |
| `library/oos_root_cause.csv` | OOS root-cause source columns with an explicit header and normalized empty values. |

## Joins that silently lose rows

These are properties of the data, not of the code, and they move with every drop. **Use a
left join, count the misses, and say in the output how many rows fell out.** No figures are
kept here: they would be stale by the next refresh, and measuring one is a single command.

| Join | What disappears, and why |
| --- | --- |
| `listings_GR*.csv` → `products.csv`, `sap_display` = `sap_article` | A listed article with no product-master row. The listings workbook is the newer drop, so a miss means the product master has not caught up. An inner join drops it with no error. |
| the same two files, comparing `selling_class` | Matched articles whose band disagrees. The listings workbook wins — it is the dated refresh. |
| `display_components.csv` → `products.csv` | Most displays do not resolve. The mapping spans the whole range including `SPECIAL BUY`, which the product master excludes by design. |

To measure any of them now:

```powershell
python -c "import csv,glob;m={r['sap_article'] for r in csv.DictReader(open('data/library/products.csv',encoding='utf-8',newline=''))};l={r['sap_display'] for p in glob.glob('data/library/listings_GR0*.csv') for r in csv.DictReader(open(p,encoding='utf-8',newline=''))};print('listed',len(l),'unmatched',len(l-m))"
```

Everything else checks out: keys are unique in every file, the hierarchy nests correctly by
prefix, and every DIF reference resolves — records to sets, days to catalogue, carve-outs to
day rows, store members to `stores.csv`.

## Provenance and regeneration

One script per family; the product-master family has two sources. Run from the workspace
root, giving the path of the drop as supplied.

| Family | Source | Script |
| --- | --- | --- |
| listings | The Active listings workbook, `Active listings Refreshed <DDMMYYYY>.xlsx`. The current library came from the `02112026` workbook supplied to the ignore-DIF package's run, read from there before that run consumed (deleted) it. | `extract_listings.py` |
| display-component | The `Display_Component.csv` drop, source header `MATNR,CNN`. | `extract_display_components.py` |
| DIF | `manual/dif_knowledge.json`, the maintained master — the only source kept in the workspace. | `extract_dif_knowledge.py` |
| product-master | `all_prod_info_serena.csv` — a manual pull by Serena — plus the newer `Product_Info.csv` mapping drop. | `extract_product_master.py` |
| OOS root-cause | `oos_root_cause.csv`, headerless, three fields per row. | `extract_oos_root_cause.py` |

```powershell
python scripts/extract_listings.py           --input "<path-to-Active-listings-workbook.xlsx>"
python scripts/extract_display_components.py --input "<path-to-Display_Component.csv>"
python scripts/extract_dif_knowledge.py      --input data/manual/dif_knowledge.json
python scripts/extract_product_master.py     --input "<path-to-all_prod_info_serena.csv>" --product-info "<path-to-Product_Info.csv>"
python scripts/extract_oos_root_cause.py     --input "<path-to-oos_root_cause.csv>"
```

The same rules hold for all five. `--input` is required — a script never guesses which drop
to read. `--output-dir` defaults to `data/library`, resolved from the script's own location,
so it holds from any working directory. Files are overwritten in place, source order is
preserved, and the output is byte-identical for an unchanged input. The hierarchy lookups
are the one exception to source order: each is sorted by its code. The listings extraction
also reads `manual/store_overrides.csv`; the product-master extraction requires both product
drops.

### How the stats blocks maintain themselves

The two stats blocks in this file — product-master and DIF — are each rewritten by their own
script, and prose outside the markers is left exactly as it was. The two scripts decide
differently when to do it:

- `extract_dif_knowledge.py` rewrites its block whenever the resolved output directory is
  the default `data/library`, whether `--output-dir` was omitted or named it explicitly.
- `extract_product_master.py` rewrites its block only when `--output-dir` is omitted. Passing
  `--output-dir data/library` explicitly refreshes the CSVs but leaves its stats block stale,
  with no warning and exit `0` — so omit the option for a real refresh.

A run with a different `--output-dir` leaves this file untouched, so a throwaway run cannot
corrupt the catalogue. Never write a marker line anywhere else in this file. When the
markers are not one intact pair, the two scripts react differently:

| Script | Marker missing, or end before start | Marker duplicated |
| --- | --- | --- |
| `extract_dif_knowledge.py` | Prints one warning, leaves this file untouched and still exits `0`. | Same: one warning, file untouched, exit `0`. |
| `extract_product_master.py` | Exits `1` with `error: could not update product-master stats …`, after its four CSVs were already written; this file is untouched. | Not detected: it replaces everything from the first start marker to the first end marker after it, whatever lies between, and exits `0`; a copy outside that span stays. |

If the DIF knowledge file carries a structure version the script does not recognise, the
run stops, names the version it saw and writes nothing at all. That refusal is the signal to
extend the script and §DIF event knowledge by hand before the file can be flattened.

## OOS root-cause family

### Schema — `oos_root_cause.csv`

| Column | Type | Source |
| --- | --- | --- |
| `oos_root_cause_code` | text | First source field, preserved as a string. |
| `oos_root_cause_description` | text | Second source field. |
| `responsible_team` | text | Third source field; empty where the source said `N/A`. |

The source drop has no header. Extraction adds the header, strips surrounding whitespace,
converts the third-field sentinel to empty, and preserves every row in source order without
sorting or deduplication. A row with a field count other than three stops extraction before
any output is written. The run summary reports the data-row count. Business interpretation
belongs in [business-context](../.github/instructions/business-context.instructions.md#oos-root-causes).

## Product-master family

`products.csv` is the in-scope product master merged from Serena's extract and the newer
Product_Info mapping. It holds `CORE`, `COUNTRY_SPECIFIC` and `SEASONAL`; `SPECIAL BUY` and
rows with no class are excluded. Its three hierarchy lookup files are built from every row
in Serena's extract whatever its class, so they stay complete references rather than
mappings limited to the in-scope range.

<!-- product-master-stats:start -->
<!-- Rewritten by scripts/extract_product_master.py on every default run. Do not edit by hand. -->

| Merge decision | Articles |
| --- | --- |
| Dropped: in Serena, moved out of scope by Product_Info | 72 |
| Description replaced from Product_Info | 58 |
| Selling class taken from Product_Info | 7881 |
<!-- product-master-stats:end -->

### Schema — `products.csv`

| Column | Description |
| --- | --- |
| `sap_article` | Serena `DISPLAY` / Product_Info `MATNR` article code. Unique within the file. |
| `description` | Product description selected by the merge rules below. |
| `class` | Range class: `CORE`, `COUNTRY_SPECIFIC` or `SEASONAL`. Where both drops carry the article, Product_Info's class wins — it is the newer drop. |
| `selling_class` | Sales-velocity band. Empty where the source has none. |
| `category`, `commodity_group`, `sub_commodity_group` | acg / cg / scg text. All three are empty together when the source node cannot resolve. |
| `scg_code` | Eight-digit scg code: Product_Info `SCG_NODE` on a `both` or `product_info` row when it is valid, otherwise Serena `MERCH_CAT_NODE`. Empty when neither is a valid scg code. |
| `catch_weight` | `true` where Serena `ZZ_CHK_WEIGHT` is `C`, `false` for another Serena value, or empty when a Product_Info-only article is absent from Serena. |
| `source` | Which drop the article's in-scope membership came from: `both`, `serena`, or `product_info`. |

### Schema — `hierarchy_acg.csv`, `hierarchy_cg.csv`, `hierarchy_scg.csv`

Three files on one pattern: a code, its authoritative text, and its parent code. All codes
are derived from `MERCH_CAT_NODE` and are strings with leading zeros intact.

| File | Columns |
| --- | --- |
| `hierarchy_acg.csv` | `acg_code` (4 digits), `category` |
| `hierarchy_cg.csv` | `cg_code` (6), `commodity_group`, `acg_code` |
| `hierarchy_scg.csv` | `scg_code` (8), `sub_commodity_group`, `cg_code` |

Each is sorted by its code column. Names are **not** unique across parents — the same
`sub_commodity_group` text appears under several different codes — so join on the code,
never the text.

### Quirks handled in the product-master extraction

| Quirk in the source | What the CSVs contain |
| --- | --- |
| In Serena's extract, the unnamed first column is a row index; `PRODUCTCLASS` and `COMM_GROUP_DESC` do not add useful product-master information. | All three source columns are dropped. |
| Product_Info's `PRDHA` is a numeric twin of `PROD_H` (`00001`=`CR`, `00002`=`SB`, `00003`=`SEA`, `00004`=`CS`), and its `ACG_NODE` and `CG_NODE` are the 4- and 6-digit prefixes of `SCG_NODE` on every row. | All three are dropped as derivable — `PROD_H` already carries the class, and an acg or cg code is the first 4 or 6 characters of an scg code. |
| Serena's extract carries `CORE`, `SPECIAL BUY`, `SEASONAL`, `COUNTRY_SPECIFIC` and empty classes. | `CORE`, `COUNTRY_SPECIFIC` and `SEASONAL` rows enter `products.csv`; `SPECIAL BUY` and empty-class rows do not. Every Serena row still contributes its hierarchy mapping whatever the class. |
| Some Serena rows are non-merchandise, or lack a category plus a valid eight-digit hierarchy node. | They are excluded from the hierarchy lookups; the run summary counts them. |
| A Serena row can carry a node that is not a valid eight-digit scg code. | Its `scg_code`, `category`, `commodity_group` and `sub_commodity_group` are left empty, rather than carrying an unresolvable value. |
| Product_Info uses short codes for the range class (`CR`, `CS`, `SEA`, `SB`) and bare digits for selling class. | The codes are expanded to the full class names and digits `1`–`5` to the five selling-class labels. An unrecognised code is left as-is, so it falls out of scope rather than being read as `CORE`. |
| An in-scope Serena article that Product_Info carries as `SB` has been moved out of scope by the newer drop. | It is omitted; the run summary names every dropped article. Serena rows absent from Product_Info remain with `source=serena`, while in-scope Product_Info articles Serena does not have are appended in source order. |
| Both drops carry the article. | Product_Info supplies the range class, a genuinely changed description, any non-empty selling class, and hierarchy fields when its scg code is valid; otherwise Serena supplies the value. |
| Product_Info has no catch-weight field. | Serena supplies catch weight wherever the article appears there in any class; it is empty only when the article is absent from Serena. |

## Display-component family

### Schema — `display_components.csv`

| Column | Type | Description |
| --- | --- | --- |
| `sap_display` | text | Source `MATNR` code for the display. |
| `sap_component` | text | Source `CNN` code for a component of that display. |

Two properties of the mapping are worth knowing before using it. There are **no duplicate
display-component pairs** — a pair appears at most once. And some codes appear in **both**
columns: one article can be a display here and a component there, so a bare code is not
self-identifying. Resolve it by the column it came from. The run summary reports both
figures on every extraction; everything else about the file's shape — distinct counts, how
many components a display carries, code lengths — is a `csv` read away.

## Listings family

### Schema — `stores.csv` and `manual/store_overrides.csv`

`stores.csv` carries `region` (`GR01`–`GR08`), `store` (e.g. `G382`, unique across regions),
`state` (Australian state or territory code) and `suburb`.

`manual/store_overrides.csv` is hand-maintained — the only file under `data/` that a person
edits as routine input to an extraction. It supplies store details the workbook is missing,
keyed by `store` with `state` and `suburb` columns; leave a value empty to supply nothing.

The workbook wins: an override applies only where the extracted value for that column is
empty, and never replaces one the workbook provides. A row for an unknown store, or for a
store that was not blank, is ignored silently. The file may be absent — the run says so and
carries on. A header other than `store,state,suburb`, or the same `store` on two rows, stops
the run with an error.

### Schema — `listings_GR*.csv`

All 8 files share these 14 columns in this order: `region`, `sap_display`, `description`,
`class`, `selling_class`, `article_status`, `rp_type`, `dc_status`, `store_status`,
`category`, `order_area_id`, `order_area_desc`, `commodity_group`, `sub_commodity_group`.

| Column | Note |
| --- | --- |
| `region` | Matches the region in the file name. |
| `sap_display` | SAP article number. Never empty — rows without one are dropped. |
| `rp_type` | Replenishment type, e.g. `M7`, `S7`. |
| `dc_status`, `store_status` | Code and text together, e.g. `10 Active`, `20 To be Discontinued`. |
| `order_area_id`, `order_area_desc` | Order area code and name, e.g. `MIN - Main-MAX`. Always empty together. |

The rest are self-describing: `description`, `class`, `selling_class`, `article_status`,
`category`, `commodity_group`, `sub_commodity_group`.

### Source sheets

| Sheet | Becomes | Header row |
| --- | --- | --- |
| `Store List` | `stores.csv` | 1 |
| `Listing with Selling Class` | `listings_GR*.csv` | 3 |

The run takes a third option, `--overrides`, defaulting to `manual/store_overrides.csv`,
and prints the resolved overrides path alongside each file's row count and the number of
dropped rows.

Every run ends with a `Store blanks:` report of the stores still missing a `state` or
`suburb` **after** the overrides are applied — `Store blanks: none`, or a count followed by
one line per store with its region and store code. After a refresh brings in a new blank,
that report is the prompt to add a row to `manual/store_overrides.csv` and re-run. Blanks
never fail the run; it still exits `0`.

### Quirks handled during extraction

The run summary carries the counts for a given drop; they are not repeated here.

| Quirk in the workbook | What the CSVs contain |
| --- | --- |
| `REGION` is filled only on the first row of each region block and blank on the rest, in both sheets. | Forward-filled downwards, so every row carries its region. |
| The literal string `(blank)` is used as a "no value" marker — in `Order Area ID` / `Order Area Desc` on listing rows, and in `STATE` / `SUBURB` on store rows. | Converted to an empty field; the string `(blank)` never appears in a CSV. Listing rows stay empty and both columns are always blank together; store rows are then filled from `manual/store_overrides.csv`. |
| Some listing rows carry only a region and order-area/commodity values, with no article. | Dropped. Any row with an empty `SAP_DISPLAY` is skipped and counted in the run summary. |
| Some `DESCRIPTION` values have a leading space. | Leading and trailing whitespace is stripped from every value in every column. |

## DIF event knowledge

The `library/dif_*.csv` family is flattened out of `manual/dif_knowledge.json`, the
maintained record of the Demand Influencing Factors finally loaded for a set of Australian
retail events. What it records, what it cannot tell you, its patch history and how to query,
rebuild and patch it are in
[dif-event-knowledge](../.github/instructions/dif-event-knowledge.instructions.md). What
follows is structure only.

Everything the knowledge file declares about itself — its structure version, when it was
generated and what it was built from — is written into the block below by the script, and so
is never re-typed here. Row counts and coverage are not: they are in the CSVs.

<!-- dif-stats:start -->
<!-- Rewritten by scripts/extract_dif_knowledge.py on every default run. Do not edit by hand. -->

| Field | Value |
| --- | --- |
| `schema_version` | `1.0` |
| `generated_on` | `2026-12-08` |
| Source file | `data/manual/dif_knowledge.json` |

Built from 33 declared inputs in 14 groups (patch, patch10, patch11, patch12, patch2, patch3, patch4, patch5, patch6, patch7, patch8, patch9, prior, store), contributing 1304082 source rows. The declared
paths are provenance only; nothing reads them.
<!-- dif-stats:end -->

### Schema — `manual/dif_knowledge.json`

Seven top-level keys:

| Key | Holds |
| --- | --- |
| `schema_version` | Version of this structure, currently `"1.0"`. |
| `generated_on` | ISO date the file was last generated or patched. |
| `sources` | Provenance: one `{"path": …, "rows": …}` entry per input, plan module or upload tree, keyed `<generation>_<kind>`. Nothing reads the paths; what each generation did is in the event-DIF knowledge §Patch history. |
| `location_sets` | Catalogue of distinct location footprints, keyed `L001`, `L002`, … |
| `product_sets` | Catalogue of distinct product footprints, keyed `P001`, `P002`, … |
| `difs` | Catalogue of every DIF id used, keyed by the full id. |
| `records` | The payload: one entry per event window that shipped at least one day. |

`location_sets`, `product_sets` and `difs` exist only to keep `records` small. Every entry in
them is referenced by at least one record, and every reference from a record resolves.

**`location_sets`** — three shapes; the level is the business intent, not a store list:

| Level | Shape |
| --- | --- |
| `national` | `{"level": "national"}` |
| `state` | `{"level": "state", "states": ["QLD"]}` — codes from `ACT`, `NSW`, `QLD`, `SA`, `VIC`, `WA`, sorted; the ACT never occurs at this level. |
| `store` | `{"level": "store", "stores": ["G113", "G466"]}` — `G` plus three digits, sorted. |

**`product_sets`** — three shapes:

| Level | Shape |
| --- | --- |
| `all` | `{"level": "all"}` — the whole assortment, upload node `00`. |
| `ACG` | `{"level": "ACG", "codes": ["0010", "0011"]}` — four-digit acg codes. |
| `SCG` | `{"level": "SCG", "codes": ["00010101", "00010102"]}` — eight-digit scg codes. |

**`difs`** — one entry per full id, e.g. `"ZUSR:BASE:ADV:SH1_BTSW1_T1T2"`, with
`event_group`, `day_index` and the optional `segment` and `term_pair`, meaning what the
same-named columns of `dif_catalogue.csv` mean below. The id itself encodes the same
information (`SH1_BTSW1_T1T2` = school holiday day 1, back-to-school weekend 1, terms 1→2),
but only for a reader who already knows the abbreviations.

**`records`** — one entry per event window:

```json
{
  "id": "R332",
  "event": "The Royal Queensland Show",
  "year": 2025,
  "window": ["2025-08-13", "2025-08-15"],
  "locations": "L033",
  "products": "P001",
  "days": [
    { "date": "2025-08-13", "dif": "ZUSR:BASE:ADV:EKKAWED_QLD1" },
    { "date": "2025-08-14", "dif": "ZUSR:BASE:ADV:EKKAWED_QLD2" },
    { "date": "2025-08-15", "dif": "ZUSR:BASE:ADV:EKKAWED_QLD3" }
  ]
}
```

| Field | Meaning |
| --- | --- |
| `id` | `R` plus a zero-padded three-digit sequence, in array order. A handle only. |
| `event` | The raw event name, exactly as the planners wrote it — `school_holiday_NSW`, not the group. |
| `year` | The instance year, an integer. The window can spill outside it. |
| `window` | `[first day, last day]` of the planned window, inclusive — not the days that shipped. |
| `locations`, `products` | Keys into `location_sets` and `product_sets`. |
| `days` | The days that actually shipped, sorted by date. Never empty. Each holds `date`, `dif` (a key into `difs`) and, only when there are carve-outs, `not_applied`. |

Records are sorted by `event`, then `year`, then the window's first day, then the `products`
key.

**`not_applied`** — a list of rectangular blocks, each
`{"stores": ["G030", "G220"], "products": ["00010101", "00010102"]}`: every store × every
product in it is excluded on that date. The blocks together reproduce the excluded point set
exactly, in as few blocks as possible, and are sorted by their first store id. `stores` is
always a list of store ids, whatever the record's level; `products` is drawn from the
record's own product set, `["00"]` for an `all` set.

**Conventions** — a patch keeps every one:

- **Dates** are ISO `YYYY-MM-DD` everywhere, including inside `window`. The source uploads
  used `DD.MM.YYYY`; that form never appears here.
- **Ids** `R###`, `L###`, `P###` are zero-padded to three digits and allocated in the order
  the file first uses them. They are stable within one version of the file only: a patch
  that adds records may renumber, so never cite an id across versions.
- **Sorting** — `difs` keys are sorted; state codes, store ids and product codes inside a
  set are sorted; `days` by date; `records` as above.
- **Codes are strings.** `"0010"` is not `10`.
- **Absent means absent.** Optional fields — `segment`, `term_pair`, `not_applied` — are
  omitted, never `null`.

### Schema — `manual/dif_original_state_upload_stores.csv`

The original state-upload store list: the stores the producing project expanded every
`state` footprint with — the store master of that time minus G618, G621, G644, G671 and
G741. A fixed historical record, not a dataset: no script reads or writes it, a
regeneration of `library/stores.csv` never changes it, and no patch edits it. Actual reach
and event-DIF rebuild and delete rows are taken from it instead of the current
`library/stores.csv` — see the event-DIF knowledge §Intent versus reach. Stores the master
gained later, such as G598, are absent by design.

| Column | Description |
| --- | --- |
| `region` | `GR01`–`GR08`. |
| `store` | Store id, `G`+3 digits. Unique. |
| `state` | State or territory code of that time; a `state` footprint is matched on this column. |
| `suburb` | Suburb of that time. |

Rows keep the order of the store master they came from. The file follows the workspace CSV
contract.

### Schema — the DIF family

`dif_records.csv` is the payload, one row per event window. `dif_record_days.csv` hangs off
it, one row per day that shipped. Three catalogue files — `dif_catalogue.csv`,
`dif_location_sets.csv` and `dif_product_sets.csv` — resolve the keys a record carries. The
two carve-out files list the store × product blocks a day did *not* apply to.

Keys: `record_id` is `R`+3 digits, `location_set` `L`+3, `product_set` `P`+3. Dates are ISO
`YYYY-MM-DD`. `record_id` is a handle only — it carries no meaning and is stable within one
version of the knowledge file, not across versions.

**`dif_records.csv`** — one row per event window that shipped at least one day.

| Column | Description |
| --- | --- |
| `record_id` | Unique. |
| `event` | Event name exactly as the planners wrote it, e.g. `The Royal Queensland Show`, `school_holiday_NSW`. |
| `year` | Instance year. A window can spill outside it. |
| `window_start`, `window_end` | The **planned** window, both inclusive — not the days that shipped. |
| `location_set`, `product_set` | Keys into the two set files. |
| `location_level`, `product_level` | `national`/`state`/`store` and `all`/`ACG`/`SCG`. Copied from the referenced set so this file can be filtered by footprint without a join. |

**`dif_record_days.csv`** — one row per day a record actually shipped, in date order.

| Column | Description |
| --- | --- |
| `record_id`, `date` | The day the DIF is in force. |
| `dif` | Key into `dif_catalogue.csv`. The full id, `ZUSR:BASE:ADV:` prefix included. |
| `carve_out_blocks` | How many carve-out blocks this record-day has. `0` is the usual case. |

**`dif_catalogue.csv`** — one row per distinct DIF id referenced by a record-day.

| Column | Description |
| --- | --- |
| `dif` | The full DIF id. Unique. |
| `event_group` | Event family, e.g. `school_holiday`. State-specific event names collapse into a shared group and its DIF ids. |
| `day_index` | Which day of the window the id marks, counting from `1` over the days that survived the window's weekday filter. |
| `segment` | Named sub-case within the group, e.g. `back_to_school_weekend_1`. Empty where the source registry carried none. |
| `term_pair` | School-term boundary the window sits on, raw `long form \| short form` shape. Empty where the source registry carried none. |

**`dif_location_sets.csv`** and **`dif_product_sets.csv`** — long form, one row per member.

| File | Columns | Member column holds |
| --- | --- | --- |
| `dif_location_sets.csv` | `location_set`, `level`, `member` | A state code such as `QLD` at `state`, a store id such as `G113` at `store`, empty at `national` — which contributes exactly one row. |
| `dif_product_sets.csv` | `product_set`, `level`, `code` | A node code as a string with leading zeros kept: 4 characters at `ACG`, 8 at `SCG`, empty at `all` — which contributes exactly one row. |

**`dif_carve_out_stores.csv`** and **`dif_carve_out_products.csv`** — the store × product
blocks a day did *not* apply to. A block is the rectangle of its stores and its products,
split across the two files so neither has to repeat the cross product.

| Column | Description |
| --- | --- |
| `record_id`, `date` | Together a row of `dif_record_days.csv`. |
| `block` | 1-based position of the block within that record-day's carve-out list. Never exceeds that row's `carve_out_blocks`. Matches across both files. |
| `store` | Store id, `G`+3 digits. Always explicit, whatever the record's own footprint level. |
| `product` | Always one the record's product set already claimed. `00` where the record's product level is `all`. |

### Quirks handled in the flattening

| Quirk in the JSON | What the CSVs contain |
| --- | --- |
| `segment` and `term_pair` are omitted entirely when there is no value — never `null`. | A zero-length field. The strings `None` and `null` never appear. |
| A `national` footprint carries no store list, and an `all` product set carries no code list. | One row with an empty `member` or `code`, so the set still exists in the long-form file and every reference from a record resolves. |
| `not_applied` is omitted from a day with no carve-outs. | `carve_out_blocks` reads `0` and the day has no rows in either carve-out file. |
| Codes are strings with leading zeros: `0010` is not `10`. | Copied through verbatim, never re-typed as an integer. |
| Days nest inside records, and carve-out blocks nest inside days. | Flattened into separate files keyed by `record_id`, then `record_id` + `date`, then those plus `block`. Order follows the JSON throughout: records in array order, days in date order, blocks and list members in list order. |
| A footprint level is the business intent, not shorthand for a list. | Levels are preserved as declared. A `state` footprint is never flattened into its stores and a `store` footprint is never widened into a state; the script never joins to `stores.csv`. Expanding a footprint is left to whoever reads the data. |

Nothing in the flattened files marks a store as a late-store patch copy; that record is in
the event-DIF knowledge.

## File format

Every generated CSV follows the workspace CSV contract — UTF-8 without a BOM, LF endings,
one `snake_case` header row, empty values as zero-length fields, source order preserved —
stated once in
[workspace data conventions](../.github/instructions/workspace-data-conventions.instructions.md)
§CSV conventions, which also covers adding a dataset.
