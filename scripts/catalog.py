"""Export field metadata only, never examples, rows or secrets."""

import csv
import json
import os
import sqlite3
from pathlib import Path

import openpyxl

root = Path(os.getenv("BI_SOURCE", "../New_Dream_Data_Developer_Interview_面试题"))
path = (root / "database/local/candidate.sqlite").resolve()
db = sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)
book = openpyxl.load_workbook(root / "02_PRACTICE_DATA.xlsx", read_only=True, data_only=True)
mapping = {
    "q2_current_orders": "q2_local_order",
    "q2_independent_export": "q2_platform_order",
    "q3_assumptions": "q3_assumptions",
}
catalog = {}
docs = [
    "# 字段字典与来源映射",
    "",
    "下表只包含结构。字段类型沿用 SQLite 声明，? 表示可空。每份源表以表名作为 ods.record 的 dataset，以主键数组作为 business_key。",
    "",
    "|工作表|CSV|数据集 / SQLite 表|行数|主键|外键|",
    "|---|---|---|---:|---|---|",
]
for sheet, filename, total, *_ in book.worksheets[0].iter_rows(min_row=6, values_only=True):
    if not filename or not filename.endswith(".csv"):
        continue
    stem = Path(filename).stem
    name = mapping.get(stem, stem.removeprefix("q3_").removeprefix("q4_"))
    assert name.isidentifier()
    cols = db.execute(f'pragma table_info("{name}")').fetchall()
    keys = [c[1] for c in sorted(cols, key=lambda c: c[5]) if c[5]]
    fields = {c[1]: c[2] + ("" if c[3] else "?") for c in cols}
    refs = {r[3]: [r[2], r[4]] for r in db.execute(f'pragma foreign_key_list("{name}")')}
    with (root / "data_csv" / filename).open(encoding="utf-8-sig", newline="") as f:
        rows = csv.reader(f)
        assert list(fields) == next(rows) and keys
        assert (
            sum(1 for _ in rows) == total == db.execute(f'select count(*) from "{name}"').fetchone()[0]
        )
    catalog[name] = {"sheet": sheet, "file": filename, "fields": fields, "keys": keys, "refs": refs}
    relations = ", ".join(f"{k} → {t}.{col}" for k, (t, col) in refs.items())
    docs.append(f"|{sheet}|{filename}|{name}|{total}|{', '.join(keys)}|{relations or '—'}|")
assert len(catalog) == 22
for name, table in catalog.items():
    docs += [
        "",
        f"## {name}",
        "",
        "、".join(f"`{col} {dtype}`" for col, dtype in table["fields"].items()),
    ]
docs += ["", "明细、汇总及服务层的粒度与单位见 [数仓映射](Data-Warehouse.md)。"]
Path("warehouse/catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n")
Path("docs/Data-Dictionary.md").write_text("\n".join(docs) + "\n")
print(len(catalog), "tables,", sum(len(t["fields"]) for t in catalog.values()), "fields checked")
