# Lab Quick Reference (30–45 Min Session)

Run all commands from the repository root after `pip install -e ".[dev]"`.

- **No Docker / offline?** Add `--memory` to Lab 0, Lab 1, Lab 2 (`qdrant-preflight` and `lab2_qpp_agent_loop.py`), and Lab 3.
- **30-min fast track:** Run Lab 0 (`--memory`) + Lab 1 (`--memory`) + Lab 2 (`--memory` + `exit 2`), then inspect `labs/lab3_broken_benchmark.py` vs `labs/lab3_fixed_benchmark.py`.

## Lab 0 — Seed Collections & Artifacts

```bash
python labs/lab0_seed.py           # uses $QDRANT_URL or http://localhost:6333
python labs/lab0_seed.py --memory  # in-memory fallback (no Docker/server)
```

## Lab 1 — Skills, MCP Grounding & `query_points()`

```bash
npx skills add qdrant/skills/meta/qdrant-advisor
curl -s https://qdrant.tech/llms.txt | head -n 25
curl "https://search.qdrant.tech/md/documentation?q=prefetch+fusion+query_points"

python labs/lab1_query_api.py --memory
python labs/lab1_query_api.py --memory --boost-recency
```

## Lab 2 — Preflight Gate (`exit 2`) & QPP Loop

```bash
# Healthy check (exit 0; omit --memory if using Docker or Qdrant Cloud)
qdrant-preflight check \
  --memory \
  --collection agent_demo \
  --sparse-name bm25 \
  --request labs/artifacts/my-request.json \
  --bm25-avg-len 18.0 --measured-avg-len 18.0 \
  --labeled-query-count 50 \
  --output results/check_ok.json

# Misconfigured check (exit 2; omit --memory if using Docker or Qdrant Cloud)
qdrant-preflight check \
  --memory \
  --collection agent_demo_broken \
  --sparse-name bm25 \
  --request labs/artifacts/bad-nested-fusion.json \
  --strict \
  --output results/check_fail.json

# Deterministic QPP fallback loop
python labs/lab2_qpp_agent_loop.py --memory
```

## Lab 3 — Benchmark Audit

```bash
python labs/lab3_broken_benchmark.py   # inspect flaws # A through # F
python labs/lab3_fixed_benchmark.py    # reference fix writing results/lab3_heldout.jsonl
```
