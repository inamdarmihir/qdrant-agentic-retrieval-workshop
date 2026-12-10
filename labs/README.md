# Hands-On Workshop Labs (30–45 Min)

Every lab below runs in seconds with **zero model downloads, zero GPU, and zero LLM API keys required**.

## Lab 0 — 90-Second Sandbox Setup

```bash
pip install -e ".[dev]"
python labs/lab0_seed.py --url "${QDRANT_URL:-}"   # or add --memory for in-memory mode
```

This creates:
- `agent_demo` (healthy: `dense` + `bm25` with `Modifier.IDF` + `tenant_id` `is_tenant=True` index)
- `agent_demo_broken` (missing `Modifier.IDF`)
- `labs/artifacts/{my-request.json, bad-nested-fusion.json, dev.json, heldout.json}`

## Lab 1 — Ground Your Agent & Run `query_points()`

1. Inspect Qdrant's machine-readable docs entry points:
   ```bash
   curl -s https://qdrant.tech/llms.txt | head -n 25
   curl "https://search.qdrant.tech/md/documentation?q=prefetch+fusion+query_points"
   ```
2. Add the zero-auth **Qdrant Docs MCP** (`https://search.qdrant.tech/mcp`) to Claude Code, Cursor, or Antigravity:
   ```bash
   claude mcp add qdrant-docs --transport http https://search.qdrant.tech/mcp
   ```
3. Run the canonical multi-stage `query_points()` pipeline:
   ```bash
   python labs/lab1_query_api.py --url "${QDRANT_URL:-}"   # or --memory
   ```

## Lab 2 — Preflight Gate (`exit 2`) & QPP Agent Loop

1. Verify the healthy collection (`exit 0`):
   ```bash
   qdrant-preflight check \
     --url "${QDRANT_URL:-http://localhost:6333}" \
     --collection agent_demo \
     --sparse-name bm25 \
     --request labs/artifacts/my-request.json \
     --bm25-avg-len 18.0 --measured-avg-len 18.0 \
     --labeled-query-count 50 \
     --output results/check_ok.json
   ```
2. Catch `idf_missing` (`error`) and `nested_fusion` (`warning`) with `--strict` (`exit 2`):
   ```bash
   qdrant-preflight check \
     --url "${QDRANT_URL:-http://localhost:6333}" \
     --collection agent_demo_broken \
     --sparse-name bm25 \
     --request labs/artifacts/bad-nested-fusion.json \
     --strict \
     --output results/check_fail.json
   echo "Exit code: $?"
   ```
3. Run the deterministic **Query Performance Prediction (QPP)** self-correcting agent loop:
   ```bash
   python labs/lab2_qpp_agent_loop.py --url "${QDRANT_URL:-}"   # or --memory
   ```

## Lab 3 — Break the Agent's Benchmark (Pair Challenge)

1. Run [`lab3_broken_benchmark.py`](lab3_broken_benchmark.py) and spot all six flaws (`# A`–`# F`) in 2.5 minutes:
   ```bash
   python labs/lab3_broken_benchmark.py
   ```
2. Compare against the fixed reference [`lab3_fixed_benchmark.py`](lab3_fixed_benchmark.py):
   ```bash
   python labs/lab3_fixed_benchmark.py
   ```
