---
name: my-qdrant-search-check
description: Verify Qdrant hybrid search, sparse BM25 Modifier.IDF configuration, and tenant filters in Python code. Use when adding, editing, or debugging Qdrant retrieval pipelines or collections in this repository.
allowed-tools: Read Grep Bash(pytest:*) Bash(python:*) Bash(python3:*)
---

# Qdrant Hybrid Search Guardrails

## 1. When & Why (Rules)
- **Use modern Query API:** Always call `client.query_points()` with `models.Prefetch(...)` and root `models.FusionQuery(fusion=models.Fusion.DBSF)` instead of deprecated `client.search()`.
- **Keep rare keywords sharp:** Configure `models.SparseVectorParams(modifier=models.Modifier.IDF)` on sparse BM25 vectors so common words never drown out exact domain terms.
- **What NOT to do:** Never nest `FusionQuery` inside `Prefetch` unintentionally (runs shard-locally), and never drop `tenant_id` filters on retry.

## 2. Step-by-Step + Code Mode Script
1. Edit the retriever or collection schema (for example `labs/lab1_query_api.py`).
2. Run the deterministic verification script (executes `pytest -q` + `qdrant-preflight` cleanly):
   ```bash
   python .claude/skills/my-qdrant-search-check/scripts/verify_search.py
   # (or `python scripts/verify_search.py` when inside this skill directory)
   ```
3. On failure, consult `references/CHECK_RULES.md` for detailed guidance.

## 3. Error Recovery (Never "Try Again")
| Finding Code | Concrete Fix |
| --- | --- |
| `idf_missing` | Recreate sparse vector config with `models.SparseVectorParams(modifier=models.Modifier.IDF)` |
| `nested_fusion` | Move `FusionQuery(fusion=Fusion.DBSF)` to top-level `client.query_points(..., query=...)` |
| `undersized_prefetch_limit` | Raise each `Prefetch.limit` to `2x–10x` the outer `limit` |
| `unscoped_tenant_idf` | Pass `params=models.SearchParams(idf=models.IdfCorpusParams(corpus=tenant_filter))` |
