"""Q2: keep the original snapshot, repair only the warehouse projection."""

import json
from collections import Counter
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from .sources import SOURCE, normalize, require


def key(row):
    return row["channel_id"], row["external_order_id"]


def in_scope(row):
    local = (
        datetime.fromisoformat(row["ordered_at"])
        .replace(tzinfo=UTC)
        .astimezone(ZoneInfo("America/Los_Angeles"))
    )
    return (row["channel_id"], row["status"], row["currency"], str(local.date())) == (
        1,
        "OPEN",
        "USD",
        "2026-09-21",
    )


def compare(base, local):
    return {
        "missing": len(base.keys() - local.keys()),
        "extra": len(local.keys() - base.keys()),
        "mismatch": sum(base[k] != local[k] for k in base.keys() & local.keys()),
    }


def reconcile(data, root=SOURCE):
    base = {key(r): r for r in data["q2_platform_order"] if in_scope(r)}
    local = {key(r): r for r in data["q2_local_order"] if key(r) in base or in_scope(r)}
    require(base, "Q2: empty window")
    before = compare(base, local)
    missing = base.keys() - local.keys()
    fetched = {}
    gaps = Counter()
    with (root / "mock_api/q2_mock_api.jsonl").open(encoding="utf-8-sig") as stream:
        for i, line in enumerate(stream):
            row = normalize("q2_platform_order", json.loads(line))
            if not in_scope(row):
                continue
            k = key(row)
            require(k not in fetched, "Q2: duplicate API key")
            fetched[k] = row
            if k in missing:
                gaps[i // 500 + 1] += 1
    require(fetched == base, "Q2: incomplete or inconsistent offline API")
    logs = {p["page_no"]: p for p in data["q2_page_log"]}
    issues = [
        n for n, p in logs.items() if p["status"] != "OK" or (p["next_cursor"] and p["row_count"] < 500)
    ]
    # Extra keys require review. Never silently discard a local transaction.
    after = compare(base, local | fetched)
    require(not any(after.values()), "Q2: unresolved discrepancy")
    orders = [
        {
            "channel_id": k[0],
            "external_id": k[1],
            "ordered_at": row["ordered_at"] + "+00:00",
            "amount": row["order_total"],
            "repaired": k in missing or local[k] != row,
        }
        for k, row in fetched.items()
    ]
    return (
        orders,
        list(fetched.values()),
        {"before": before, "after": after, "gaps": dict(gaps), "abnormal_pages": issues},
    )
