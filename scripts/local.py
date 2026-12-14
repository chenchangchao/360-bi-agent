"""Isolated developer cluster. No external DSN is accepted."""

import hashlib
import os
import secrets
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

import psycopg
from psycopg import sql

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / ".runtime"
DATA = PRIVATE / "pgdata"
AUTH = PRIVATE / "local.env"
PORT = 54636
ROLES = ("owner", "app", "etl", "agent")


def credentials():
    PRIVATE.mkdir(exist_ok=True, mode=0o700)
    if not AUTH.exists():
        with AUTH.open("x") as f:
            AUTH.chmod(0o600)
            for role in ROLES:
                print(f"BI_{role.upper()}_PASSWORD={secrets.token_hex(24)}", file=f)
    return dict(line.split("=", 1) for line in AUTH.read_text().splitlines())


def connect(role, db="bi360"):
    assert role in ROLES and db in ("postgres", "bi360")
    key = f"BI_{role.upper()}_PASSWORD"
    password = os.environ.get(key) if role != "owner" else None
    return psycopg.connect(
        host="127.0.0.1",
        hostaddr="127.0.0.1",
        port=PORT,
        dbname=db,
        user="bi_" + role,
        password=password or credentials()[key],
        connect_timeout=4,
        autocommit=True,
        sslmode="disable",
        gssencmode="disable",
    )


def vector():
    cache = ROOT / ".cache"
    cache.mkdir(exist_ok=True)
    archive = cache / "pgvector.tar.gz"
    if not archive.exists():
        subprocess.run(
            [
                "curl",
                "-fsSL",
                "https://codeload.github.com/pgvector/pgvector/tar.gz/refs/tags/v0.8.1",
                "-o",
                archive,
            ],
            check=True,
        )
    if (
        hashlib.sha256(archive.read_bytes()).hexdigest()
        != "a9094dfb85ccdde3cbb295f1086d4c71a20db1d26bf1d6c39f07a7d164033eb4"
    ):
        raise SystemExit("pgvector archive checksum mismatch")
    src = cache / "pgvector-0.8.1"
    if not src.exists():
        with tarfile.open(archive) as tar:
            tar.extractall(cache, filter="data")
    subprocess.run(["make", "-C", src, "-j4", "OPTFLAGS=", "with_llvm=no"], check=True)
    ext = PRIVATE / "extension"
    ext.mkdir(exist_ok=True)
    lib = next(p for p in src.glob("vector.*") if p.suffix in (".so", ".dylib"))
    shutil.copy(lib, PRIVATE / lib.name)
    for script in (src / "sql").glob("vector--*.sql"):
        shutil.copy(script, ext)
    (ext / "vector.control").write_text(
        (src / "vector.control").read_text().replace("$libdir/vector", "vector")
    )


def start():
    auth = credentials()
    if not (DATA / "PG_VERSION").exists():
        subprocess.run(
            [
                "initdb",
                "-D",
                DATA,
                "-U",
                "bi_owner",
                "--pwfile=/dev/stdin",
                "--auth=scram-sha-256",
                "--locale=C",
                "-E",
                "UTF8",
            ],
            input=auth["BI_OWNER_PASSWORD"] + "\n",
            text=True,
            check=True,
        )
        config = DATA / "postgresql.conf"
        with config.open("a") as f:
            print("listen_addresses = '127.0.0.1'\nport = 54636\nunix_socket_directories = ''", file=f)
            print(f"extension_control_path = '{PRIVATE}:$system'", file=f)
            print(f"dynamic_library_path = '{PRIVATE}:$libdir'", file=f)
    if not (PRIVATE / "extension/vector.control").exists():
        vector()
    if subprocess.run(
        ["pg_ctl", "-D", DATA, "status"], check=False, stdout=subprocess.DEVNULL
    ).returncode:
        subprocess.run(["pg_ctl", "-D", DATA, "-l", PRIVATE / "server.log", "-w", "start"], check=True)
    with connect("owner", "postgres") as db:
        if not db.execute("select 1 from pg_database where datname='bi360'").fetchone():
            db.execute("create database bi360")


def migrate():
    auth = credentials()
    with connect("owner") as db, db.transaction():
        db.execute("select pg_advisory_xact_lock(36001)")
        for role in ROLES[1:]:
            name = "bi_" + role
            if not db.execute("select 1 from pg_roles where rolname=%s", (name,)).fetchone():
                db.execute(
                    sql.SQL("create role {} login password {}").format(
                        sql.Identifier(name), sql.Literal(auth[f"BI_{role.upper()}_PASSWORD"])
                    )
                )
        db.execute(
            "create table if not exists public.bi_migrations(version text primary key, digest text not null)"
        )
        for path in sorted((ROOT / "packages/database/migrations").glob("*.sql")):
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            old = db.execute(
                "select digest from public.bi_migrations where version=%s", (path.name,)
            ).fetchone()
            if old and old[0] != digest:
                raise SystemExit("Changed migration: " + path.name)
            if not old:
                db.execute(path.read_text())
                db.execute("insert into public.bi_migrations values (%s,%s)", (path.name, digest))
                print("Applied", path.name)
        print(
            "pgvector",
            db.execute("select extversion from pg_extension where extname='vector'").fetchone()[0],
        )


def check():
    for role in ROLES[1:]:
        with connect(role) as db:
            schema_count = db.execute(
                "select count(*) from pg_namespace where nspname in ('ods','dwd','dws','ads','app','agent')"
            ).fetchone()[0]
            assert schema_count == 6
            if role == "etl":
                assert db.execute("select has_table_privilege('ods.record','insert')").fetchone()[0]
            else:
                db.execute("select * from ads.overview limit 1")
                for query in ("select * from ods.record limit 1", "delete from dwd.orders where false"):
                    try:
                        db.execute(query)
                    except (psycopg.errors.InsufficientPrivilege, psycopg.errors.ReadOnlySqlTransaction):
                        continue
                    raise AssertionError("unexpected privilege")
            if role == "agent":
                assert db.execute("show transaction_read_only").fetchone()[0] == "on"
            print(role, "access OK")
    with connect("owner") as db:
        assert db.execute("select '[3,4]'::vector <-> '[0,0]'::vector").fetchone()[0] == 5
        print("vector distance OK")


if __name__ == "__main__":
    os.chdir(ROOT)
    command = sys.argv[1]
    if command == "stop":
        subprocess.run(["pg_ctl", "-D", DATA, "-m", "fast", "-w", "stop"], check=True)
    else:
        {"secrets": credentials, "db": start, "migrate": migrate, "db-check": check}[command]()
