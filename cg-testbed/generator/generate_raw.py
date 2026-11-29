#!/usr/bin/env python3
"""Deterministic Calder Drinks raw Excel (.xlsx) generator for cg-testbed.

Adapted from 01_calder_base_data_generator.py for local execution (zero Databricks/dbutils deps).
Writes .xlsx files with realistic defects:
  - Two sheets (Sales_Data + Metadata_Notes)
  - A title row above the header row
  - Mixed date formats (YYYY-MM-DD, DD/MM/YYYY, DD-Mon-YYYY)
  - Duplicate (store_id, sku_id, week_start) rows
  - Null values in units_sold, net_revenue, and region
  - One file with an extra column (promo_channel) to exercise schema drift

Generated files are written to cg-testbed/generator/output/ (gitignored).
Upload them manually to gs://<raw-bucket>/calder/.
"""

from __future__ import annotations

import argparse
import random
import xml.sax.saxutils as sax
import zipfile
from pathlib import Path

SKUS = [
    ("SKU-001", "Calder Cola 330ml", 1.25),
    ("SKU-002", "Calder Cola Zero 330ml", 1.25),
    ("SKU-003", "Calder Ginger Beer 500ml", 1.85),
    ("SKU-004", "Calder Sparkling Water 1L", 0.95),
    ("SKU-005", "Calder Tonic 200ml", 1.10),
    ("SKU-006", "Calder Lemonade 500ml", 1.40),
]
REGIONS = ["North", "South", "Midlands", "Scotland", "London"]
DATE_FORMATS = ["2026-01-05", "05/01/2026", "05-Jan-2026"]


def _col_letter(idx: int) -> str:
    res = ""
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        res = chr(65 + rem) + res
    return res


def _sheet_xml(rows: list[list[object]]) -> str:
    body = []
    for r_idx, row in enumerate(rows, start=1):
        cells = []
        for c_idx, val in enumerate(row, start=1):
            if val is None or val == "":
                continue
            ref = f"{_col_letter(c_idx)}{r_idx}"
            if isinstance(val, (int, float)):
                cells.append(f'<c r="{ref}"><v>{val}</v></c>')
            else:
                esc = sax.escape(str(val))
                cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{esc}</t></is></c>')
        body.append(f'<row r="{r_idx}">{"".join(cells)}</row>')
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(body)}</sheetData>'
        "</worksheet>"
    )


def write_xlsx(path: Path, sheets: list[tuple[str, list[list[object]]]]) -> None:
    """Write a valid multi-sheet .xlsx file using Python stdlib only."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        sheet_overrides = "".join(
            f'<Override PartName="/xl/worksheets/sheet{i}.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            for i in range(1, len(sheets) + 1)
        )
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            f"{sheet_overrides}</Types>",
        )
        zf.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="xl/workbook.xml"/></Relationships>',
        )
        wb_sheets = "".join(
            f'<sheet name="{sax.escape(name)}" sheetId="{i}" r:id="rId{i}"/>'
            for i, (name, _) in enumerate(sheets, start=1)
        )
        zf.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            f"<sheets>{wb_sheets}</sheets></workbook>",
        )
        wb_rels = "".join(
            f'<Relationship Id="rId{i}" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            f'Target="worksheets/sheet{i}.xml"/>'
            for i in range(1, len(sheets) + 1)
        )
        zf.writestr(
            "xl/_rels/workbook.xml.rels",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f"{wb_rels}</Relationships>",
        )
        for i, (_, rows) in enumerate(sheets, start=1):
            zf.writestr(f"xl/worksheets/sheet{i}.xml", _sheet_xml(rows))


def build_weekly_rows(rng: random.Random, week_label: str, extra_col: bool = False) -> list[list[object]]:
    title_row = [f"Calder Drinks Weekly Sales Export - {week_label} (Internal Use Only)"]
    headers = ["store_id", "region", "sku_id", "sku_name", "week_start", "units_sold", "gross_revenue", "discount_amount", "net_revenue"]
    if extra_col:
        headers.append("promo_channel")

    rows: list[list[object]] = [title_row, headers]
    for store_idx in range(1, 26):
        store_id = f"ST-{store_idx:04d}"
        region: object = None if store_idx == 7 else REGIONS[store_idx % len(REGIONS)]
        for sku_id, sku_name, price in SKUS:
            units: object = None if (store_idx == 3 and sku_id == "SKU-002") else rng.randint(5, 120)
            gross = round((units or 0) * price, 2)
            discount = round(gross * rng.choice([0.0, 0.05, 0.10]), 2)
            net: object = None if (store_idx == 11 and sku_id == "SKU-005") else round(gross - discount, 2)
            date_str = DATE_FORMATS[(store_idx + int(sku_id[-1])) % len(DATE_FORMATS)]
            row = [store_id, region, sku_id, sku_name, date_str, units, gross, discount, net]
            if extra_col:
                row.append(rng.choice(["endcap", "flyer", "none"]))
            rows.append(row)

    # Plant exact duplicate rows
    rows.append(list(rows[2]))
    rows.append(list(rows[5]))
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Calder Drinks raw .xlsx files with realistic defects.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parent / "output")
    args = parser.parse_args()

    rng = random.Random(args.seed)
    meta_rows = [
        ["Calder Drinks Export Metadata"],
        ["key", "value"],
        ["source_system", "calder_erp_excel"],
        ["seed", args.seed],
        ["notes", "Row 1 of Sales_Data is a title banner; headers start on Row 2."],
    ]

    f1 = args.out_dir / "calder_sales_2026_w01.xlsx"
    f2 = args.out_dir / "calder_sales_2026_w02_drift.xlsx"
    write_xlsx(f1, [("Sales_Data", build_weekly_rows(rng, "2026-W01", extra_col=False)), ("Metadata_Notes", meta_rows)])
    write_xlsx(f2, [("Sales_Data", build_weekly_rows(rng, "2026-W02", extra_col=True)), ("Metadata_Notes", meta_rows)])
    print(f"Generated:\n  {f1}\n  {f2}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
