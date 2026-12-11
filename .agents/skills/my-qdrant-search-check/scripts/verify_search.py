#!/usr/bin/env python3
"""Deterministic verification script for the my-qdrant-search-check skill.

Runs offline unit tests and the read-only qdrant-preflight check (--memory)
without flooding the agent's context with raw logs ("Code Mode").
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]


def run(cmd: list[str], allow_codes: set[int] | None = None) -> int:
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    ok = proc.returncode == 0 or (allow_codes and proc.returncode in allow_codes)
    if not ok:
        print(f"[FAIL] {' '.join(cmd)} (exit={proc.returncode})", file=sys.stderr)
        if proc.stdout:
            print(proc.stdout.strip(), file=sys.stderr)
        if proc.stderr:
            print(proc.stderr.strip(), file=sys.stderr)
        sys.exit(proc.returncode or 1)
    return proc.returncode


def main() -> None:
    run([sys.executable, "-m", "pytest", "-q"])
    print("[OK] pytest passed")

    req = ROOT / "labs" / "artifacts" / "my-request.json"
    bad = ROOT / "labs" / "artifacts" / "bad-nested-fusion.json"

    run([
        sys.executable, "-m", "qdrant_workshop.cli", "check", "--memory",
        "--collection", "agent_demo", "--request", str(req),
    ])
    print("[OK] agent_demo preflight passed (exit 0)")

    code = run([
        sys.executable, "-m", "qdrant_workshop.cli", "check", "--memory",
        "--collection", "agent_demo_broken", "--request", str(bad), "--strict",
    ], allow_codes={2})
    if code != 2:
        print(f"[FAIL] Expected exit 2 for agent_demo_broken, got {code}", file=sys.stderr)
        sys.exit(1)
    print("[OK] agent_demo_broken caught misconfiguration (exit 2)")


if __name__ == "__main__":
    main()
