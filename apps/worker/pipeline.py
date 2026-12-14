"""Atomic publication of a single frozen scenario; upsert only new or changed rows."""

import argparse
import json
import time
from hashlib import sha256

import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb

from scripts.local import connect

from .cost import costs
from .forecast import plans
from .reconcile import reconcile
from .sources import CATALOG, SOURCE, key_for, load, require


def batches(db, table, keys, rows):
    """Set-based upsert. Identifiers come only from the internal output models."""
    fields = list(rows[0])
    update = [k for k in fields if k not in keys]
    compare = [k for k in update if k not in {"run_id", "origin"}]

    def names(cols, alias=None):
        return sql.SQL(",").join(sql.Identifier(alias, c) if alias else sql.Identifier(c) for c in cols)

    query = sql.SQL("""
        insert into {table} as target ({fields})
        select {fields} from jsonb_populate_recordset(null::{table}, %s)
        on conflict ({keys}) do update set ({update})=row({new})
        where row({old_values}) is distinct from row({new_values})
    """).format(
        table=sql.Identifier(*table.split(".")),
        fields=names(fields),
        keys=names(keys),
        update=names(update),
        new=names(update, "excluded"),
        old_values=names(compare, "target"),
        new_values=names(compare, "excluded"),
    )
    return sum(
        db.execute(query, (Jsonb(rows[i : i + 2000]),)).rowcount for i in range(0, len(rows), 2000)
    )


def publish(db, kind, run_id, root):
    data, duplicates = load(kind, root)
    orders, api, audit = reconcile(data, root)
    cost_rows = costs(data)
    plan_rows = plans(data)
    require(len(orders) == 10120 and len(cost_rows) == 12, "unexpected frozen snapshot size")
    data["q2_mock"] = api
    records = []
    hashes = {}
    for dataset, rows in data.items():
        spec = "q2_platform_order" if dataset == "q2_mock" else dataset
        origin = {
            "csv": "data_csv/" + CATALOG[spec]["file"],
            "xlsx": "02_PRACTICE_DATA.xlsx#" + CATALOG[spec]["sheet"],
            "sqlite": "database/local/candidate.sqlite#" + spec,
        }[kind]
        if dataset == "q2_mock":
            origin = "mock_api/q2_mock_api.jsonl"
        hashes[dataset] = sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
        for r in rows:
            records.append(
                {
                    "dataset": dataset,
                    "business_key": json.dumps(key_for(spec, r)),
                    "payload": r,
                    "origin": origin,
                    "run_id": run_id,
                }
            )
    changed = {}
    for table, keys, rows in [
        ("ods.record", ["dataset", "business_key"], records),
        ("dwd.orders", ["channel_id", "external_id"], orders),
        ("dwd.cost", ["work_id"], cost_rows),
        ("dwd.plan", ["sku"], plan_rows),
    ]:
        changed[table] = batches(db, table, keys, rows)
        size = db.execute(
            sql.SQL("select count(*) from {}").format(sql.Identifier(*table.split(".")))
        ).fetchone()[0]
        require(size == len(rows), f"{table}: snapshot key loss, refusing deletion")
    actual = db.execute("select sum(orders),sum(repaired) from ads.overview").fetchone()
    require(actual == (len(orders), sum(r["repaired"] for r in orders)), "ADS mismatch")
    return {"audit": audit, "duplicates": duplicates, "changed": changed, "fingerprints": hashes}


def execute(kind="csv", root=SOURCE, attempts=3):
    for attempt in range(1, attempts + 1):
        try:
            with connect("etl") as db:
                run_id = db.execute(
                    "insert into app.run(source,attempt,status) values(%s,%s,'running') returning id",
                    (kind, attempt),
                ).fetchone()[0]
                try:
                    with db.transaction():
                        db.execute("select pg_advisory_xact_lock(36002)")
                        report = publish(db, kind, run_id, root)
                        db.execute(
                            "update app.run set finished=now(), status='success',summary=%s where id=%s",
                            (Jsonb(report), run_id),
                        )
                    return report
                except Exception as exc:
                    if not db.closed:
                        db.execute(
                            "update app.run set finished=now(),status='failed',summary=%s where id=%s",
                            (Jsonb({"error": type(exc).__name__}), run_id),
                        )
                    raise
        except (psycopg.OperationalError, TimeoutError) as exc:
            print("transient error", type(exc).__name__, "attempt", attempt)
            if attempt == attempts:
                raise
            time.sleep(0.25 * 2 ** (attempt - 1))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", choices=["csv", "xlsx", "sqlite"], default="csv")
    result = execute(parser.parse_args().source)
    print({k: v for k, v in result.items() if k != "fingerprints"})
