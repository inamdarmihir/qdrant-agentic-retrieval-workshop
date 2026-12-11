---
name: my-qdrant-search-check
description: Verify Qdrant hybrid search, sparse BM25 Modifier.IDF configuration, and tenant filters in Python code. Use when adding, editing, or debugging Qdrant retrieval pipelines or collections in this repository.
allowed-tools: Read Grep Bash(pytest:*) Bash(python:*)
---

# Qdrant Hybrid Search Guardrails (Claude Code Starter Skill)

Mirror of [`.agents/skills/my-qdrant-search-check/SKILL.md`](../../../.agents/skills/my-qdrant-search-check/SKILL.md) for **Claude Code** (which scans `.claude/skills/` and `~/.claude/skills/`).

> **Pro tip:** For risky operations (e.g., `/deploy` or production mutations), add `disable-model-invocation: true` so only you can trigger it with `/skill-name`. Add `context: fork` to run verbose checks in an isolated subagent.

## 1. When & Why (Rules)
- **Use modern Query API:** Always call `client.query_points()` with `models.Prefetch(...)` and root `models.FusionQuery(fusion=models.Fusion.DBSF)` instead of deprecated `client.search()`.
- **Keep rare keywords sharp:** Configure `models.SparseVectorParams(modifier=models.Modifier.IDF)` on sparse BM25 vectors so common words never drown out exact domain terms.
- **What NOT to do:** Never nest `FusionQuery` inside `Prefetch` unintentionally (runs shard-locally), and never drop `tenant_id` filters on retry.

## 2. Step-by-Step + Verify
1. Edit the retriever or collection schema (for example `labs/lab1_query_api.py`).
2. Run offline unit tests:
   ```bash
   pytest -q
   ```
3. Run the 1-second read-only preflight check:
   ```bash
   python -m qdrant_workshop.cli check --memory --collection agent_demo --request labs/artifacts/my-request.json
   ```

## 3. Error Recovery (Never "Try Again")
| Finding Code | Root Cause | Concrete Fix |
| --- | --- | --- |
| `idf_missing` | Sparse BM25 created with `Modifier.NONE` | Recreate sparse index with `Modifier.IDF` |
| `nested_fusion` | `FusionQuery` nested inside `Prefetch` | Move `FusionQuery` to top-level `query_points(..., query=...)` |
| `undersized_prefetch_limit` | `Prefetch.limit < 2x` outer `limit` | Increase `Prefetch.limit` to `2x–10x` outer `limit` |
