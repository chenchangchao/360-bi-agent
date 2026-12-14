from pathlib import Path

required = [
    "apps/web",
    "apps/api",
    "apps/agent",
    "apps/worker",
    "packages/database",
    "packages/contracts",
    "packages/shared",
    "warehouse",
    "data",
    "evaluation",
    "mcp-servers",
    "infrastructure",
    "scripts",
    "tests",
    "docs/adr",
    "README.md",
    "AGENTS.md",
    "Makefile",
    ".gitignore",
    ".env.example",
    "compose.yaml",
]
missing = [p for p in required if not Path(p).exists()]
if missing:
    raise SystemExit(f"Missing: {missing}")
print("Structure OK", len(required))
