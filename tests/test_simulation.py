import json
from collections import Counter
from statistics import mean

from apps.worker.simulate import ROOT, generate


def test_reproducible_and_linked():
    rows = list(generate())
    assert rows == list(generate()) and rows != list(generate(seed=361))
    by_id = lambda kind: {r["id"]: r for r in rows if r["kind"] == kind}
    customers = by_id("customer")
    orders = by_id("sale")
    campaigns = by_id("campaign")
    paid = Counter()
    sold = Counter()
    for row in orders.values():
        assert row["customer"] in customers
        sold[row["product"], row["date"]] += 1
        if row["campaign"]:
            paid[row["campaign"]] += 1
            assert campaigns[row["campaign"]]["product"] == row["product"]
    balances = {}
    for r in rows:
        if r["kind"] == "inventory":
            assert r["opening"] == balances.get(r["product"], r["opening"])
            assert sold[r["product"], r["date"]] == r["sold"]
            assert r["opening"] + r["received"] - r["sold"] == r["closing"] >= 0
            balances[r["product"]] = r["closing"]
        if r["kind"] == "ticket":
            assert orders[r["order"]]["customer"] in customers
        if r["kind"] == "campaign":
            assert paid[r["id"]] == r["conversions"] <= r["clicks"]


def test_expectations():
    expected = json.loads((ROOT / "evaluation/scenarios.json").read_text())
    for size in ("small", "medium", "large"):
        rows = [r for r in generate(size) if r["kind"] in {"campaign", "ticket", "inventory"}]
        for case in expected["expectations"]:

            def values(period, field, case=case, rows=rows):
                start, end = expected[period]
                return [
                    r[field]
                    for r in rows
                    if r["product"] == case["product"] and start <= r["date"] <= end and field in r
                ]

            metric = case["metric"]
            if metric == "sales_ratio":
                value = sum(values("window", "sold")) / sum(values("baseline", "sold"))
            elif metric == "lost_units":
                value = sum(values("window", "lost"))
            elif metric == "ad_conversion":
                value = sum(values("window", "conversions")) / sum(values("window", "clicks"))
            else:
                value = mean(values("window", "first_reply_minutes")) / mean(
                    values("baseline", "first_reply_minutes")
                )
            assert value < case["threshold"] if case["operator"] == "lt" else value > case["threshold"]
