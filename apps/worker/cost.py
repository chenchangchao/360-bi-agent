"""Q3 simulation for single-unit work orders, no writes to source ERP."""

from collections import Counter, defaultdict
from decimal import Decimal as D

from .sources import require


def costs(data):
    def index(name, key):
        return {r[key]: r for r in data[name]}

    lots = index("inventory_lot", "lot_id")
    units = index("serialized_unit", "unit_id")
    lines = index("sales_order_line", "sales_order_line_id")
    orders = index("sales_order", "sales_order_id")
    boms = index("bom", "bom_id")
    rules = index("q3_assumptions", "parameter")
    labor = D(rules["labor_per_unit"]["value"])
    stock = Counter()
    for r in data["stock_balance"]:
        if r["warehouse_id"] == 1 and r["stock_bucket"] == "SELLABLE":
            stock[r["lot_id"]] += r["quantity"]
    fees = defaultdict(D)
    for r in data["sales_order_charge"]:
        if r["status"] == "POSTED":
            require(r["currency"] == "USD", "Q3 currency")
            fees[r["sales_order_id"]] += D(r["amount"])
    used_units = set()
    used_orders = set()
    results = []
    for job in sorted(data["work_order"], key=lambda r: r["work_order_id"]):
        unit = units[job["unit_id"]]
        line = lines[job["sales_order_line_id"]]
        order = orders[line["sales_order_id"]]
        bom = boms[job["bom_id"]]
        require(
            job["warehouse_id"] == unit["warehouse_id"] == 1
            and job["status"] == "PLANNED"
            and unit["status"] == "AVAILABLE",
            "Q3: invalid unit",
        )
        require(
            unit["unit_id"] not in used_units and order["sales_order_id"] not in used_orders,
            "Q3: expected single-unit order",
        )
        used_units.add(unit["unit_id"])
        used_orders.add(order["sales_order_id"])
        require(
            line["ordered_qty"] == 1
            and not line["cancelled_qty"]
            and line["status"] == "OPEN"
            and order["currency"] == "USD",
            "Q3: invalid sale",
        )
        require(
            bom["status"] == "ACTIVE" and bom["output_product_id"] == line["product_id"],
            "Q3: invalid BOM",
        )
        parts = [p for p in data["bom_line"] if p["bom_id"] == job["bom_id"]]
        inputs = [p["product_id"] for p in parts if p["flow"] == "CONSUME"]
        recovered = [p for p in parts if p["flow"] == "RECOVER"]
        base = unit["current_product_id"]
        require(
            len(set(inputs)) == len(inputs) == 3
            and base in inputs
            and len(recovered) == 2
            and all(p["quantity"] == 1 for p in parts),
            "Q3: invalid quantities",
        )
        allocation = sum(D(p["allocated_unit_value"]) for p in recovered)
        require(
            allocation
            == sum(
                D(rules[k]["value"]) for k in ("recovered_ram_allocation", "recovered_ssd_allocation")
            ),
            "Q3: allocation mismatch",
        )
        total = labor - allocation
        chosen = []
        for pid in [base] + sorted(set(inputs) - {base}):
            candidates = [
                k
                for k, l in lots.items()
                if l["product_id"] == pid
                and stock[k] > 0
                and (pid != base or k == unit["current_lot_id"])
            ]
            require(candidates, "Q3: insufficient stock")
            lot = min(candidates, key=lambda k: (lots[k]["received_at"], k))
            require(lots[lot]["currency"] == "USD", "Q3: currency")
            stock[lot] -= 1
            chosen.append(lot)
            total += D(lots[lot]["unit_cost"])
        contribution = D(order["order_total"]) - fees[order["sales_order_id"]] - total
        results.append(
            {
                "work_id": job["work_order_id"],
                "lots": chosen,
                "cost": str(total),
                "contribution": str(contribution),
            }
        )
    return results
