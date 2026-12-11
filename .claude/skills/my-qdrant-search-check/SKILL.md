---
name: my-qdrant-search-check
description: Verify Qdrant hybrid search, sparse BM25 Modifier.IDF configuration, and tenant filters in Python code. Use when adding, editing, or debugging Qdrant retrieval pipelines or collections in this repository.
allowed-tools: Read Grep Bash(pytest:*) Bash(python:*)
---

# Qdrant Hybrid Search Guardrails

## 1. When & Why (Rules)
- **Use modern Query API:** Always call `client.query_points()` with `models.Prefetch(...)` and root `models.FusionQuery(fusion=models.Fusion.DBSF)` instead of deprecated `client.search()`.
- **Keep rare keywords sharp:** Configure `models.SparseVectorParams(modifier=models.Modifier.IDF)` on sparse BM25 vectors so common words never drown out exact domain terms.
- **What NOT to do:** Never nest `FusionQuery` inside `Prefetch` unintentionally (runs shard-locally), and never drop `tenant_id` filters on retry.

## 2. Step-by-Step + Verify
1. Edit the retriever or collection schema (for example `labs/lab1_query_api.py`).
2. Run the deterministic verification script (executes `pytest` + `qdrant-preflight` cleanly):
   ```bash
   python scripts/verify_search.py
   ```
3. If any check fails, consult `references/CHECK_RULES.md` for the exact fix (never just "try again").
