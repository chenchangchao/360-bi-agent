"""Linked synthetic facts with independent, observable interventions."""

import argparse
import json
import random
from datetime import date, timedelta
from pathlib import Path

import polars as pl

from .sources import ROOT, SOURCE, normalize

SCALES = {"small": 1, "medium": 10, "large": 100}


def dimension(name, root):
    path = root / "data_csv" / f"q3_{name}.csv"
    if not path.is_file():
        return []
    return [normalize(name, r) for r in pl.read_csv(path, infer_schema=False).to_dicts()]


def generate(size="small", seed=360, root=SOURCE):
    rng = random.Random(seed)
    scale = SCALES[size]
    products = sorted(
        (p for p in dimension("product", root) if p["product_type"] in ("FINISHED", "RESALE")),
        key=lambda r: r["product_id"],
    )
    wh = next((w["warehouse_id"] for w in dimension("warehouse", root) if w["warehouse_id"] == 2), 2)
    for i in range(4):
        yield {
            "kind": "product",
            "id": i,
            "sku": products[i]["sku"] if i < len(products) else f"SIM-{i}",
            "price": (80 + 10 * i) * 100,
        }
    for i in range(100 * scale):
        yield {"kind": "customer", "id": i, "segment": rng.choice(["new", "repeat", "business"])}
    stock = [40 * scale] * 4
    for day in range(28):
        when = str(date(2026, 10, 5) + timedelta(days=day))
        for pid in range(4):
            scope = {"date": when, "product": pid, "warehouse": wh}
            affected = day >= 21
            baseline = 20 * scale + rng.randint(-2, 2) * scale
            desired = baseline // 2 if affected and pid == 0 else baseline
            opening = stock[pid]
            receipt = 0 if affected and pid == 1 else max(0, 40 * scale - opening)
            sold = min(opening + receipt, desired)
            stock[pid] = opening + receipt - sold
            clicks = 100 * scale
            paid = min(sold, (2 if affected and pid == 2 else 10) * scale)
            campaign = f"{day}-{pid}"
            yield dict(
                kind="campaign",
                id=campaign,
                clicks=clicks,
                conversions=paid,
                spend_cents=clicks * 75,
                **scope,
            )
            yield dict(
                kind="inventory",
                opening=opening,
                received=receipt,
                sold=sold,
                closing=stock[pid],
                lost=desired - sold,
                **scope,
            )
            for j in range(sold):
                order = f"{campaign}-{j}"
                yield dict(
                    kind="sale",
                    id=order,
                    customer=rng.randrange(100 * scale),
                    campaign=campaign if j < paid else None,
                    amount_cents=(80 + 10 * pid) * 100,
                    **scope,
                )
                if j % 5 == 0:
                    wait = rng.randint(6, 12) * (8 if affected and pid == 3 else 1)
                    yield dict(kind="ticket", order=order, first_reply_minutes=wait, **scope)


def write(size, seed):
    out = ROOT / "data" / f"{size}-{seed}.jsonl"
    tmp = out.with_suffix(".jsonl.tmp")
    with tmp.open("w") as f:
        for record in generate(size, seed):
            print(json.dumps(record, sort_keys=True), file=f)
    tmp.replace(out)
    print("Generated", Path(out).name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--size", choices=SCALES, default="small")
    parser.add_argument("--seed", type=int, default=360)
    args = parser.parse_args()
    write(args.size, args.seed)
