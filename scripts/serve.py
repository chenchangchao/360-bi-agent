"""Foreground local processes, no parent .env propagation."""

import os
import secrets
import subprocess
import sys

from local import PRIVATE, ROOT, credentials


def password():
    config = ROOT / ".env"
    if config.is_file():
        for line in config.read_text().splitlines():
            if line.startswith("BI_ADMIN_PASSWORD=") and line.split("=", 1)[1].strip():
                return line.split("=", 1)[1].strip()
    path = PRIVATE / "admin"
    if not path.exists():
        with path.open("x") as stream:
            path.chmod(0o600)
            stream.write(secrets.token_urlsafe(32))
    return path.read_text().strip()


def main():
    safe = {
        k: v
        for k, v in os.environ.items()
        if k in {"PATH", "HOME", "LANG", "TMPDIR", "TERM", "USER", "SHELL"}
    }
    safe["NEXT_TELEMETRY_DISABLED"] = "1"
    action = sys.argv[1]
    args = {
        "api": ["bun", "--no-env-file", "apps/api/src/server.ts"],
        "agent": [
            sys.executable,
            "-m",
            "uvicorn",
            "apps.agent.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "3612",
        ],
        "web": [
            "node",
            "node_modules/next/dist/bin/next",
            "dev",
            "--webpack",
            "-H",
            "127.0.0.1",
            "-p",
            "3610",
        ],
        "start": ["node", "node_modules/next/dist/bin/next", "start", "-H", "127.0.0.1", "-p", "3610"],
    }
    if action in ("api", "agent"):
        key = "BI_APP_PASSWORD" if action == "api" else "BI_AGENT_PASSWORD"
        safe[key] = credentials()[key]
        if action == "api":
            safe["BI_ADMIN_PASSWORD"] = password()
    elif action == "verify":
        safe["BI_ADMIN_PASSWORD"] = password()
        subprocess.run(["node", "tests/browser.mjs"], env=safe, check=True)
        return
    else:
        os.chdir(ROOT / "apps/web")
    os.execvpe(args[action][0], args[action], safe)


if __name__ == "__main__":
    main()
