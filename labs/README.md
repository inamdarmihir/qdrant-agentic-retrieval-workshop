# Workshop Single-Lab Terminal Cheat Sheet
**Before Your Coding Agent Tunes Retrieval, Run a Preflight**

Activate `.venv` once from the repository root (`source .venv/bin/activate`). Everything runs **100% offline with `--memory`** on real Qdrant documentation and BEIR SciFact data.

## Run the Complete Single Lab (One Command)

```bash
python labs/workshop_lab.py   # runs seed -> preflight -> query -> 50/50 BEIR SciFact eval
```

## Or Run Stage by Stage During the Talk

### Step 1 — Seed Real Qdrant Docs + BEIR SciFact (`agent_demo`, `agent_demo_broken`, `agent_scifact`)
```bash
python labs/workshop_lab.py --step seed
pytest -q
```

### Demo 1 — Inspect Qdrant Skills Before Writing Code
```bash
curl -s "https://skills.qdrant.tech/search?query=hybrid+idf" | head -n 15
cat .agents/skills/my-qdrant-search-check/SKILL.md
```

### Step 2 — 1-Second Preflight Gate (`exit 2` Red Light vs. `exit 0` Green Light)
```bash
# Broken config -> exit 2 (stop before tuning!)
python -m qdrant_workshop.cli check --memory \
  --collection agent_demo_broken \
  --request labs/artifacts/bad-nested-fusion.json \
  --strict
echo "exit=$?"

# Healthy config -> exit 0 (safe to tune!)
python -m qdrant_workshop.cli check --memory \
  --collection agent_demo \
  --request labs/artifacts/my-request.json
echo "exit=$?"
```
*(Shortcut to run both Red & Green checks: `python labs/workshop_lab.py --step preflight`.)*

### Step 3 — Clean Hybrid `query_points()` + Tenant-Safe QPP Guard
```bash
python labs/workshop_lab.py --step query
python labs/workshop_lab.py --step query --boost-recency
```

### Step 4 — 50-Query BEIR SciFact Benchmark + Custom Skill Check
```bash
python labs/workshop_lab.py --step eval
python .agents/skills/my-qdrant-search-check/scripts/verify_search.py
```

See [`labs/SKILL_EXERCISE.md`](SKILL_EXERCISE.md) for the 4-minute skill build & 3-minute check.
