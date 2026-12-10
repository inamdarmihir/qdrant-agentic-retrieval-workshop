# AGENTS.md — Qdrant Agentic Retrieval Engineering Contract

Follow these rules whenever modifying or benchmarking retrieval code in this repository.

## 1. Grounding & Live Documentation
- Never rely on stale model weights for Qdrant client APIs. Fetch current syntax first:
  - Index map: `https://qdrant.tech/llms.txt`
  - Markdown docs: `https://search.qdrant.tech/md/documentation?q=<topic>`
  - Symptom skills: `https://skills.qdrant.tech/` (`qdrant-advisor`)
  - Live Docs MCP: `https://search.qdrant.tech/mcp`
- Cite the Qdrant documentation URL in a short comment next to every non-trivial `qdrant_client` call.

## 2. Qdrant Query API & Schema Rules
- Use `client.query_points()` with `models.Prefetch(...)` and root-level `models.FusionQuery(...)` (never deprecated `client.search()`).
- Never nest `FusionQuery` or `RrfQuery` inside a `Prefetch` unless shard-local fusion before rescoring is explicitly intended.
- When indexing sparse BM25 vectors (`Qdrant/bm25` or un-weighted token counts), configure `models.SparseVectorParams(modifier=models.Modifier.IDF)`.
- Always create payload indexes (and `is_tenant=True` for multi-tenant `tenant_id` filters) before running filtered queries.

## 3. Benchmarking & Evaluation Discipline
- **No synthetic data:** Use real datasets or deterministic fixtures in `labs/artifacts/`. Never fabricate texts to benchmark quality.
- **Wait for readiness:** Poll `client.get_collection(name).status == models.CollectionStatus.GREEN` before measuring latency.
- **Cold vs. warm separation:** Run warm-up queries and report cold and warm latency separately. Never merge them into one mean.
- **Latency reporting:** Report Qdrant server-side time alongside client-side `p50` and `p99` (never a single mean).
- **Split hygiene:** Tune parameters only on `dev.json`. Evaluate the single chosen configuration **once** on `heldout.json` beside dense-only and BM25-only baselines.
- **Save raw evidence:** Persist per-query JSONL/CSV results to `results/`—never print only a summary number.

## 4. Safety & Deterministic Gates
- Write **only** to disposable collections prefixed with `agent_` (e.g. `agent_demo`). Never mutate or delete production collections.
- Before finalizing any change, run the read-only preflight gate (`exit 2` on error must fail the run):
  ```bash
  qdrant-preflight check --url "$QDRANT_URL" --collection agent_demo --sparse-name bm25 --request labs/artifacts/my-request.json --output results/check.json
  ```
