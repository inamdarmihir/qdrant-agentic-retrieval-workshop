# AGENTS.md — Qdrant Agentic Retrieval Engineering Contract

Follow these rules whenever modifying or benchmarking retrieval code in this repository.

## 1. Live Grounding & Official Qdrant Agent Skills
- Do not rely on stale model memory for Qdrant APIs, storage defaults, or cluster tuning.
- Install Qdrant's official live Advisor skill (fetches symptom-driven guidance on demand from `skills.qdrant.tech`):
  ```bash
  npx skills add qdrant/skills/meta/qdrant-advisor
  ```
- Or query Qdrant's live endpoints directly:
  - Agent map: `https://qdrant.tech/llms.txt`
  - Live skill search: `https://skills.qdrant.tech/search?query=<symptom>`
  - Markdown docs: `https://search.qdrant.tech/md/documentation?q=<topic>`
  - Bundled MCP servers (`.mcp.json`): `qdrant-docs` (`https://search.qdrant.tech/mcp`) and `qdrant-cloud` (`https://api.cloud.qdrant.io/mcp`)
- Cite the Qdrant documentation or skill URL in a short comment next to every non-trivial `qdrant_client` call.

## 2. Qdrant Query API, Hybrid & Multitenancy Rules
- Use `client.query_points()` with `models.Prefetch(...)` and root-level `models.FusionQuery(...)` (never deprecated `client.search()`).
- Size each `Prefetch.limit` at **2x–10x** the outer `limit` so fusion has surplus candidates (`undersized_prefetch_limit` warns otherwise).
- Never nest `FusionQuery` or `RrfQuery` inside a `Prefetch` unless shard-local fusion before rescoring is explicitly intended.
- Configure `models.SparseVectorParams(modifier=models.Modifier.IDF)` for BM25/unweighted sparse vectors.
- When filtering a sparse/BM25 query per tenant on Qdrant `v1.19+`, pass `params=models.SearchParams(idf=models.IdfCorpusParams(corpus=tenant_filter))` so IDF stats are scoped per tenant rather than shard-wide.
- Use one collection with `is_tenant=True` keyword payload indexes (and `AcornSearchParams(enable=True)` on tight metadata filters) instead of collection-per-tenant sprawl.

## 3. Benchmarking & Evaluation Discipline
- **No synthetic data:** Use real datasets or deterministic fixtures in `labs/artifacts/`. Never fabricate texts to benchmark quality.
- **Wait for readiness:** Poll `client.get_collection(name).status == models.CollectionStatus.GREEN` before measuring latency.
- **Cold vs. warm separation:** Run warm-up queries and report cold and warm latency separately (`memory` tiers: `pinned`, `cached`, `cold` in Qdrant `v1.19+`).
- **Latency reporting:** Report Qdrant server-side time alongside client-side `p50` and `p99` (never a single mean).
- **Split hygiene:** Tune parameters only on `dev.json`. Evaluate the single chosen configuration **once** on `heldout.json` beside dense-only and BM25-only baselines.
- **Save raw evidence:** Persist per-query JSONL/CSV results to `results/`—never print only a summary number.

## 4. Safety & Deterministic Gates
- Write **only** to disposable collections prefixed with `agent_` (e.g. `agent_demo`). Never mutate or delete production collections.
- Before finalizing any change, run the read-only preflight gate (`exit 2` fails on errors, or warnings with `--strict`):
  ```bash
  qdrant-preflight check --url "$QDRANT_URL" --collection agent_demo --sparse-name bm25 --request labs/artifacts/my-request.json --output results/check.json
  ```
