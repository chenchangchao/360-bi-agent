import csv
from decimal import Decimal

import pytest

from apps.worker.cost import costs
from apps.worker.forecast import fill, plans
from apps.worker.reconcile import compare, reconcile
from apps.worker.sources import SOURCE, load, unique


@pytest.fixture(scope="module")
def data():
    return load()[0]


def reference(path):
    with (SOURCE / "submission" / path).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def test_adapters(data):
    assert len(data) == 22
    for kind in ("sqlite", "xlsx"):
        assert load(kind) == (data, 0)


def test_grain(data):
    row = data["product"][0]
    assert len(unique("product", [row, row])) == 1
    with pytest.raises(ValueError, match="conflicting"):
        unique("product", [row, {**row, "sku": "conflict"}])
    with pytest.raises(ValueError, match="missing"):
        unique("product", [{**row, "sku": " "}])


def test_repair(data):
    orders, _, summary = reconcile(data)
    assert summary["before"] == {"missing": 270, "extra": 0, "mismatch": 0}
    assert summary["gaps"] == {7: 150, 21: 120}
    assert summary["abnormal_pages"] == [7, 21]
    assert not any(summary["after"].values())
    assert len(orders) == 10120 and sum(r["repaired"] for r in orders) == 270
    assert compare({1: 1}, {1: 2, 2: 2}) == {"missing": 0, "mismatch": 1, "extra": 1}


def test_batch_costs(data):
    computed = costs(data)
    expected = {r["work_order_no"]: r for r in reference("Q3/q3_order_cost.csv")}
    assert len(computed) == len(expected) == 12
    names = {j["work_order_id"]: j["work_order_no"] for j in data["work_order"]}
    for row in computed:
        r = expected[names[row["work_id"]]]
        assert row["lots"] == [int(r[c]) for c in ("base_lot", "ram_lot", "ssd_lot")]
        assert Decimal(row["cost"]) == Decimal(r["finished_unit_cost"])
        assert Decimal(row["contribution"]) == Decimal(r["order_contribution"])
    with pytest.raises(ValueError, match="insufficient"):
        costs({**data, "stock_balance": []})


def test_plans(data):
    expected = {r["sku"]: r for r in reference("Q4/replenishment.csv")}
    forecast = reference("Q4/forecast.csv")
    assert fill([1, None]) == [1, 1]
    for row in plans(data):
        r = expected[row["sku"]]
        assert row["suggested"] == int(r["suggested_qty"])
        assert row["risk"] == r["risk_date"]
        assert row["safety"] == float(r["safety_stock"])
        assert row["inbound"] == int(r["inbound"])
        assert row["available"] == int(r["available"])
        weeks = sorted((w for w in forecast if w["sku"] == row["sku"]), key=lambda w: int(w["week_no"]))
        assert row["forecast"] == [float(w["forecast_raw"]) for w in weeks]
        assert all(row["method"] == w["method"] for w in weeks)
