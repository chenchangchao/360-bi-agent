"""Three interchangeable read-only readers for the business snapshot."""

import json
import os
import sqlite3
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import openpyxl
import polars as pl

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path(
    os.getenv("BI_SOURCE", ROOT.parent / "New_Dream_Data_Developer_Interview_面试题")
).resolve()
CATALOG = json.loads((ROOT / "warehouse/catalog.json").read_text())
DECIMALS = {
    "order_total",
    "amount",
    "unit_cost",
    "unit_price",
    "allocated_unit_value",
    "cogs",
    "promo_factor",
    "inventory_value",
    "service_z",
    "lead_weeks",
    "review_weeks",
    "lead_std_weeks",
}
DATES = {
    "ordered_at",
    "source_updated_at",
    "posted_at",
    "received_at",
    "valid_from",
    "effective_from",
    "week_start",
    "eta",
    "as_of",
    "value_date",
}


def require(test, message):
    if not test:
        raise ValueError(message)


def read_raw(kind, root):
    if kind == "csv":
        for name, spec in CATALOG.items():
            frame = pl.read_csv(root / "data_csv" / spec["file"], infer_schema=False)
            require(frame.columns == list(spec["fields"]), f"{name}: schema drift")
            yield name, frame.to_dicts()
    elif kind == "xlsx":
        book = openpyxl.load_workbook(root / "02_PRACTICE_DATA.xlsx", read_only=True, data_only=True)
        try:
            for name, spec in CATALOG.items():
                rows = book[spec["sheet"]].iter_rows(min_row=5, values_only=True)
                header = next(rows)
                require(list(header) == list(spec["fields"]), f"{name}: schema drift")
                yield (
                    name,
                    [
                        dict(zip(header, row, strict=True))
                        for row in rows
                        if any(x is not None for x in row)
                    ],
                )
        finally:
            book.close()
    elif kind == "sqlite":
        file = (root / "database/local/candidate.sqlite").resolve()
        require(not Path(str(file) + "-wal").exists(), "use a closed snapshot")
        db = sqlite3.connect(file.as_uri() + "?mode=ro&immutable=1", uri=True)
        db.row_factory = sqlite3.Row
        try:
            for name in CATALOG:
                require(name.isidentifier(), "unsafe identifier")
                yield name, [dict(r) for r in db.execute(f'SELECT * FROM "{name}"')]
        finally:
            db.close()
    else:
        raise ValueError("unknown source")


def normalize(name, row):
    fields = CATALOG[name]["fields"]
    require(row.keys() == fields.keys(), f"{name}: schema drift")
    out = {}
    for key, kind in fields.items():
        v = row[key]
        value = "" if v is None else str(v).strip()
        if not value:
            require(kind.endswith("?"), f"{name}.{key}: missing")
            out[key] = None
        elif kind.startswith("INTEGER"):
            out[key] = int(value)
        elif key in DECIMALS:
            num = Decimal(value)
            require(num.is_finite(), f"{name}.{key}: nonfinite")
            out[key] = format(num.normalize(), "f")
        elif key in DATES:
            dt = datetime.fromisoformat(value)
            out[key] = dt.isoformat(" ") if len(value) > 10 else dt.date().isoformat()
        else:
            out[key] = value
    return out


def key_for(name, r):
    return tuple(r[c] for c in CATALOG[name]["keys"])


def unique(name, rows):
    by_key = {}
    for raw in rows:
        row = normalize(name, raw)
        key = key_for(name, row)
        require(key not in by_key or by_key[key] == row, f"{name}: conflicting key")
        by_key[key] = row
    require(by_key, f"{name}: empty")
    return list(by_key.values())


def load(kind="csv", root=SOURCE):
    result = {}
    duplicates = 0
    for name, rows in read_raw(kind, root):
        result[name] = unique(name, rows)
        duplicates += len(rows) - len(result[name])
    for name, spec in CATALOG.items():
        for field, (table, col) in spec["refs"].items():
            parent = {r[col] for r in result[table]}
            require(all(r[field] in parent for r in result[name]), f"{name}.{field}: orphan")
    return result, duplicates
