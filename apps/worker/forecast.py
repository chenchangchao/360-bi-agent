"""Q4: rolling evaluation, then replenishment using full precision forecasts."""

import math
import statistics as stats
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

import polars as pl

from .sources import require

AS_OF = date(2026, 9, 28)


def cents(x):
    return float(Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def fill(points):
    observed = [p for p in points if p is not None]
    require(observed, "Q4: entire window censored")
    result = []
    for i, v in enumerate(points):
        if v is None:
            neighbors = [
                points[j] for j in (i - 1, i + 1) if 0 <= j < len(points) and points[j] is not None
            ]
            v = cents(stats.mean(neighbors or observed))
        result.append(v)
    return result


def predict(model, values, horizon):
    n = len(values)
    if model == "TREND":
        line = stats.linear_regression(range(n), values)
        return [max(0, line.intercept + line.slope * (n + i)) for i in range(horizon)]
    level = values[-1] if model == "NAIVE" else stats.mean(values[-4:])
    return [level] * horizon


def choose(points):
    def score(model):
        errors = [
            round(abs(predict(model, fill(points[:i]), 1)[0] - points[i]), 2)
            for i in range(len(points) - 4, len(points))
            if points[i] is not None
        ]
        require(errors, "Q4: no holdout observations")
        return round(stats.mean(errors), 2), model != "MA4", model

    return min(("NAIVE", "MA4", "TREND"), key=score)


def weekly(data):
    frame = pl.DataFrame(data["demand_history"]).filter(pl.col("warehouse_id") == 2)
    grouped = (
        frame.group_by(["product_id", "week_start"])
        .agg(
            (pl.col("ordered_qty") - pl.col("cancelled_qty") - pl.col("returned_qty"))
            .sum()
            .alias("net"),
            pl.col("in_stock_days").unique().alias("days"),
            pl.col("promo_factor").unique().alias("promo"),
            pl.col("channel_id").n_unique().alias("channels"),
            pl.len().alias("rows"),
        )
        .sort("week_start")
    )
    for (pid,), group in grouped.partition_by("product_id", as_dict=True).items():
        require(
            group["week_start"].to_list() == [str(AS_OF - timedelta(weeks=n)) for n in range(16, 0, -1)],
            "Q4: missing week",
        )
        points = []
        for row in group.iter_rows(named=True):
            require(
                len(row["days"]) == len(row["promo"]) == 1 and row["channels"] == row["rows"] == 2,
                "Q4: invalid channel grain",
            )
            days = row["days"][0]
            promo = float(row["promo"][0])
            require(0 <= days <= 7 and promo > 0, "Q4: invalid availability or discount")
            points.append(cents(row["net"] * 7 / days / promo) if days else None)
        yield pid, points


def plans(data):
    products = {r["product_id"]: r["sku"] for r in data["product"]}
    result = []
    for pid, points in weekly(data):

        def matching(table, pid=pid):
            return [r for r in data[table] if r["warehouse_id"] == 2 and r["product_id"] == pid]

        (snap,) = [r for r in matching("inventory_snapshot") if r["as_of"] == str(AS_OF)]
        policy = max(
            (r for r in matching("supply_policy") if r["effective_from"] <= str(AS_OF)),
            key=lambda r: r["effective_from"],
        )
        available = max(0, snap["on_hand"] - snap["reserved"] - snap["blocked"])
        method = choose(points)
        values = fill(points)
        fc = predict(method, values, 8)
        lead = int(policy["lead_weeks"])
        coverage = lead + int(policy["review_weeks"])
        require(0 < coverage <= 8, "Q4: unsupported coverage")
        safety = float(policy["service_z"]) * math.sqrt(
            lead * stats.variance(values) + (stats.mean(values) * float(policy["lead_std_weeks"])) ** 2
        )
        incoming = [0] * 8
        for shipment in matching("inbound_schedule"):
            i = (date.fromisoformat(shipment["eta"]) - AS_OF).days // 7
            if shipment["status"] == "CONFIRMED" and 0 <= i < 8:
                incoming[i] += shipment["open_qty"]
        inbound = sum(incoming[:coverage])
        net = max(0, sum(fc[:coverage]) + safety - available - inbound)
        pack = int(policy["pack_size"])
        suggested = math.ceil(max(net, int(policy["moq"])) / pack) * pack if net else 0
        left = available
        risk = None
        for i, amount in enumerate(fc):
            left += incoming[i] - amount
            if left < 0 and risk is None:
                risk = str(AS_OF + timedelta(weeks=i))
        result.append(
            {
                "sku": products[pid],
                "forecast": [round(x, 2) for x in fc],
                "method": method,
                "available": available,
                "inbound": inbound,
                "safety": cents(safety),
                "coverage": coverage,
                "suggested": suggested,
                "risk": risk,
            }
        )
    require(len(result) == 4, "Q4: incomplete product coverage")
    return sorted(result, key=lambda r: r["sku"])
