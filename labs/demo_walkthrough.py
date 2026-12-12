"""One-command offline walkthrough of the workshop live demo flow (--memory).

Runs:
  1. Seed + verify `agent_demo` vs. `agent_demo_broken`
  2. Preflight gate on broken collection (`exit 2`) vs. healthy collection (`exit 0`)
  3. Clean hybrid `query_points()` search putting `Modifier.IDF` at Rank #1
  4. Starter `SKILL.md` deterministic verification script
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def step(title: str, cmd: list[str], expect_code: int = 0) -> None:
    print(f"\n=== {title} ===")
    print("$", " ".join(cmd))
    proc = subprocess.run(cmd, cwd=ROOT, text=True)
    if proc.returncode != expect_code:
        raise SystemExit(
            f"Unexpected exit code {proc.returncode} (expected {expect_code}) for: {' '.join(cmd)}"
        )
    print(f"[exit {proc.returncode} as expected]")


def main() -> None:
    py = sys.executable
    step("Step 1/4 · Seed healthy & broken demo collections", [py, "labs/lab0_seed.py", "--memory"])
    step(
        "Step 2/4 · Preflight gate catches broken config (expect exit 2)",
        [
            py, "-m", "qdrant_workshop.cli", "check", "--memory",
            "--collection", "agent_demo_broken",
            "--request", "labs/artifacts/bad-nested-fusion.json",
            "--strict",
        ],
        expect_code=2,
    )
    step(
        "Step 3/4 · Preflight passes on healthy collection (expect exit 0)",
        [
            py, "-m", "qdrant_workshop.cli", "check", "--memory",
            "--collection", "agent_demo",
            "--request", "labs/artifacts/my-request.json",
        ],
        expect_code=0,
    )
    step("Step 4/4 · Clean hybrid query + skill verification script", [py, "labs/lab1_query_api.py", "--memory"])
    step("Bonus Check · Starter SKILL.md verify_search.py", [py, ".agents/skills/my-qdrant-search-check/scripts/verify_search.py"])
    print("\nAll workshop demo steps completed cleanly.")


if __name__ == "__main__":
    main()
