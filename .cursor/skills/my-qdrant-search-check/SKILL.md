---
name: my-qdrant-search-check
description: Use when adding or debugging Qdrant hybrid search, sparse BM25 vectors, or tenant filters in this repository.
---

# Qdrant Hybrid Search Guardrails (Starter Skill Template)

Use this skill as your starting point during **Part 3** of the workshop. Keep it short, symptom-driven, and under 500 lines.

## 1. When & Why (Rules)
- **Use modern Query API:** Always call `client.query_points()` with `models.Prefetch(...)` and root `models.FusionQuery(fusion=models.Fusion.DBSF)` instead of deprecated `client.search()`.
- **Keep rare keywords sharp:** Configure `models.SparseVectorParams(modifier=models.Modifier.IDF)` on sparse BM25 vectors so common words don't drown out exact domain terms.
- **What NOT to do:** Never nest `FusionQuery` inside `Prefetch` unintentionally (runs shard-locally), and never drop `tenant_id` filters on retry.

## 2. Step-by-Step + Verify
1. Edit the retriever or collection schema (for example `labs/lab1_query_api.py`).
2. Run unit tests:
   ```bash
   pytest -q
   ```
3. Run the 1-second read-only preflight check:
   ```bash
   python -m qdrant_workshop.cli check --memory --collection agent_demo --sparse-name bm25 --request labs/artifacts/my-request.json --strict
   ```

## 3. Error Recovery (Never "Try Again")
| Finding Code | Root Cause | Concrete Fix |
| --- | --- | --- |
| `idf_missing` | Sparse BM25 created with `Modifier.NONE` | Recreate sparse index with `Modifier.IDF` |
| `nested_fusion` | `FusionQuery` nested inside `Prefetch` | Move `FusionQuery` to top-level `query_points(..., query=...)` |
| `undersized_prefetch_limit` | `Prefetch.limit < 2x` outer `limit` | Increase `Prefetch.limit` to `2x–10x` outer `limit` |
