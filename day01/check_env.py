"""Zero to FDE - environment checker for Himanshu's workbench.

Run it INSIDE WSL (Ubuntu), from the course root:
    cd ~/fde-himanshu
    uv run python day01/check_env.py

REQUIRED checks must all pass before Day 2. OPTIONAL checks (GPU, Ollama) only warn.
"""
from __future__ import annotations

import os
import platform
import shutil
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
results: list[tuple[str, str, str, bool]] = []  # (status, name, detail, required)


def run(cmd: list[str], timeout: int = 15) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout + p.stderr).strip()
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        return 127, str(exc)


def check(name: str, ok: bool, detail: str, required: bool = True) -> None:
    status = "PASS" if ok else ("FAIL" if required else "WARN")
    results.append((status, name, detail, required))


def port_open(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket() as s:
        s.settimeout(1.5)
        return s.connect_ex((host, port)) == 0


def load_env() -> dict[str, str]:
    env_file = ROOT / ".env"
    values: dict[str, str] = {}
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                values[k.strip()] = v.strip().strip('"').strip("'")
    return values


def main() -> int:
    # 1. Running inside WSL / Linux (not Windows Python)
    release = platform.release().lower()
    in_wsl = "microsoft" in release or "wsl" in release
    check("Running in WSL2 Linux", sys.platform == "linux",
          f"platform={sys.platform}, kernel={platform.release()}" + (" (WSL)" if in_wsl else ""))

    # 2. Project lives on the Linux filesystem, not /mnt/c (10x slower file I/O)
    check("Course folder on Linux disk", not str(ROOT).startswith("/mnt/"), str(ROOT))

    # 3. Python version
    v = sys.version_info
    check("Python 3.12+", v >= (3, 12), platform.python_version())

    # 4. Running inside the project's virtual environment
    check("Inside project venv", sys.prefix != sys.base_prefix, sys.prefix)

    # 5. uv
    code, out = run(["uv", "--version"])
    check("uv installed", code == 0, out.splitlines()[0] if out else "not found")

    # 6. Course packages import
    missing = []
    for mod in ("fastapi", "uvicorn", "httpx", "pydantic", "openai", "dotenv",
                "sqlalchemy", "asyncpg", "redis", "qdrant_client", "pytest"):
        try:
            __import__(mod)
        except ImportError:
            missing.append(mod)
    check("Course packages", not missing, "all present" if not missing else "missing: " + ", ".join(missing))

    # 7-8. Git and identity
    code, out = run(["git", "--version"])
    check("Git installed", code == 0, out)
    _, name = run(["git", "config", "--global", "user.name"])
    _, email = run(["git", "config", "--global", "user.email"])
    check("Git identity set", bool(name) and "@" in email, f"{name} <{email}>")

    # 9. GitHub SSH auth (exit code 1 + 'successfully authenticated' is success)
    code, out = run(["ssh", "-T", "-o", "StrictHostKeyChecking=accept-new",
                     "-o", "BatchMode=yes", "git@github.com"], timeout=20)
    check("GitHub SSH works", "successfully authenticated" in out, out.splitlines()[0] if out else "no output")

    # 10-11. Docker engine + compose (Docker Desktop WSL integration)
    code, out = run(["docker", "info", "--format", "{{.ServerVersion}}"])
    check("Docker engine reachable", code == 0, ("server " + out) if code == 0 else out[:120])
    code, out = run(["docker", "compose", "version", "--short"])
    check("Docker Compose v2", code == 0, out)

    # 12-14. Services from infra/docker-compose.yml
    check("PostgreSQL on :5432", port_open(5432), "docker compose -f infra/docker-compose.yml up -d")
    check("Redis on :6379", port_open(6379), "same compose file")
    check("Qdrant on :6333", port_open(6333), "same compose file")

    # 15. Node (Loopn dashboard is Vite + TypeScript)
    code, out = run(["node", "--version"])
    ok = code == 0 and out.startswith("v") and int(out[1:].split(".")[0]) >= 20
    check("Node.js 20+", ok, out or "not found")

    # 16-17. .env and keys (values never printed)
    env = load_env()
    gitignore = ROOT / ".gitignore"
    ignored = gitignore.exists() and ".env" in gitignore.read_text().split()
    check(".env present and git-ignored", (ROOT / ".env").exists() and ignored,
          "keys live only in .env")
    has_key = bool(env.get("GEMINI_API_KEY")) or bool(env.get("GROQ_API_KEY"))
    check("At least one LLM API key", has_key,
          "GEMINI_API_KEY=" + ("set" if env.get("GEMINI_API_KEY") else "missing")
          + ", GROQ_API_KEY=" + ("set" if env.get("GROQ_API_KEY") else "missing"))

    # 18. Optional: NVIDIA GPU visible inside WSL
    code, out = run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"])
    check("NVIDIA GPU visible in WSL", code == 0, out if code == 0 else "nvidia-smi not found", required=False)

    # 19. Optional: Ollama reachable (Windows app or WSL) on :11434
    ollama_host = os.environ.get("OLLAMA_HOST", "127.0.0.1")
    check("Ollama on :11434", port_open(11434, ollama_host.split(":")[0].replace("http://", "")),
          "optional local models", required=False)

    width = max(len(r[1]) for r in results)
    for status, name, detail, _ in results:
        print(f"[{status}] {name.ljust(width)}  {detail}")
    req = [r for r in results if r[3]]
    passed = sum(1 for r in req if r[0] == "PASS")
    print(f"\nREQUIRED: {passed}/{len(req)} passed. "
          f"OPTIONAL: {sum(1 for r in results if not r[3] and r[0] == 'PASS')}/"
          f"{sum(1 for r in results if not r[3])}.")
    if passed == len(req):
        print("Workbench ready. Paste this whole output into tonight's report.")
        return 0
    print("Fix the FAIL lines (see the troubleshooting table in the PDF), then run again.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
