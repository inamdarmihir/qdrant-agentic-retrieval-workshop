Follow `AGENTS.md` for all Qdrant retrieval code and benchmark work in this repository:

- Use `client.query_points()` with `models.Prefetch(...)` (sized 2x–10x outer `limit`) and root `models.FusionQuery(...)` (never deprecated `client.search()`).
- Configure `models.SparseVectorParams(modifier=models.Modifier.IDF)` for BM25/unweighted sparse vectors, and scope filtered sparse queries with `models.IdfCorpusParams(corpus=tenant_filter)` (`v1.19+`).
- Use `is_tenant=True` keyword payload indexes and `models.AcornSearchParams(enable=True)` on tight metadata filters; never relax `tenant_id` across fallback retries.
- Wait for `models.CollectionStatus.GREEN`, separate cold/warm latency (`p50`/`p99` + server time), tune only on `labs/artifacts/dev.json`, score `labs/artifacts/heldout.json` once, and save raw JSONL under `results/`.
- Run `qdrant-preflight check --strict` (exit 2 fails on errors/warnings) and `pytest -q` before finalizing changes.
