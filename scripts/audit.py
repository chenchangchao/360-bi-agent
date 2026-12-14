"""Check only repository candidates. Never echo matched values."""

import re
import subprocess
from pathlib import Path


def git(*args):
    return subprocess.check_output(["git", *args])


root = Path(__file__).resolve().parents[1]
assert Path(git("rev-parse", "--show-toplevel").decode().strip()) == root
files = set(git("ls-files", "--cached", "--others", "--exclude-standard", "-z").decode().split("\0")) - {
    ""
}
protected = [
    ".env",
    ".runtime/local.env",
    ".runtime/admin",
    ".runtime/pgdata/PG_VERSION",
    "data/sample.jsonl",
    "input.csv",
    "copy.sqlite",
    "source.xlsx",
    "input.pdf",
    "output/playwright/overview.png",
]
assert set(git("check-ignore", "--", *protected).decode().splitlines()) == set(protected)
sensitive = re.compile(
    rb"(?:-----BEGIN [A-Z ]*PRIVATE KEY-----|sk-[a-zA-Z0-9_-]{24,}|postgres(?:ql)?://[^\s/]+:[^\s/]+@)"
)
secrets = []
for p in (Path(".runtime/local.env"), Path(".runtime/admin"), Path(".env")):
    if not p.exists():
        continue
    for line in p.read_text().splitlines():
        if line.startswith("#"):
            continue
        value = line.split("=", 1)[-1].strip()
        if len(value) >= 12:
            secrets.append(value.encode())
for name in files:
    p = Path(name)
    if not p.exists():
        continue
    if (
        p.suffix.lower()
        in {".csv", ".sqlite", ".xlsx", ".jsonl", ".parquet", ".pdf", ".db", ".pem", ".dump"}
        or (p.name.startswith(".env") and p.name != ".env.example")
        or p.is_symlink()
    ):
        raise SystemExit(f"Review file type: {p}")
    blob = p.read_bytes()
    if sensitive.search(blob) or any(secret in blob for secret in secrets):
        raise SystemExit(f"Review possible credential in {p}")
docs = Path("docs")
for name in [
    "PRD",
    "ROADMAP",
    "Architecture",
    "Data-Profiling",
    "Database-Design",
    "Data-Warehouse",
    "ETL-Pipeline",
    "Data-Dictionary",
    "Interview-Questions",
    "Development-Journal",
    "PROJECT_STATUS",
]:
    assert (docs / f"{name}.md").stat().st_size > 100, name
assert list((docs / "adr").glob("*.md"))
for p in [Path("README.md"), *docs.rglob("*.md")]:
    for link in re.findall(r"\]\(([^)]+)\)", p.read_text()):
        if "://" not in link and not link.startswith("#"):
            assert (p.parent / link.split("#")[0]).exists(), (p, link)
print(f"Checked {len(files)} Git candidates, protected paths, document inventory and local links")
