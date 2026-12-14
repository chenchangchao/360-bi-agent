import os

import pytest

from apps.worker import pipeline
from scripts.local import connect

pytestmark = pytest.mark.skipif(
    os.getenv("BI_INTEGRATION") != "1", reason="requires isolated local Postgres"
)


def test_retry_rollback_and_increment(monkeypatch):
    real = pipeline.publish
    calls = []

    def transient(db, *args):
        calls.append(1)
        if len(calls) == 1:
            db.execute("update dwd.orders set amount=0 where repaired")
            raise TimeoutError
        return real(db, *args)

    pipeline.execute()
    monkeypatch.setattr(pipeline, "publish", transient)
    repeated = pipeline.execute("sqlite")
    assert len(calls) == 2 and not any(repeated["changed"].values())
    with connect("etl") as db:
        assert db.execute("select status from app.run order by id desc limit 2").fetchall() == [
            ("success",),
            ("failed",),
        ]
        assert db.execute("select count(*),sum(cost),sum(contribution) from dwd.cost").fetchone() == (
            12,
            9854,
            1976,
        )
        assert db.execute("select sum(orders),sum(repaired) from ads.overview").fetchone() == (
            10120,
            270,
        )
        assert db.execute("select count(*) from dwd.plan").fetchone() == (4,)


def test_changed_key_updates_only_one_row():
    # A legitimate change to one normalized row should not rewrite its neighbors.
    with connect("etl") as db, db.transaction(force_rollback=True):
        rows = db.execute(
            "select channel_id,external_id,ordered_at,amount,repaired "
            "from dwd.orders order by channel_id,external_id limit 2"
        ).fetchall()
        assert len(rows) == 2
        batch = [
            {
                "channel_id": c,
                "external_id": e,
                "ordered_at": d.isoformat(),
                "amount": str(a),
                "repaired": repaired,
            }
            for c, e, d, a, repaired in rows
        ]
        batch[0]["amount"] = str(rows[0][3] + 1)
        keys = ["channel_id", "external_id"]
        assert pipeline.batches(db, "dwd.orders", keys, batch) == 1
        assert pipeline.batches(db, "dwd.orders", keys, batch) == 0
