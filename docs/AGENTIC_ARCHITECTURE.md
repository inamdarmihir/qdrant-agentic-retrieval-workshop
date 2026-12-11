# Qdrant Agentic Retrieval Architecture

A production playbook grounded in Qdrant's official documentation and [`qdrant/skills`](https://github.com/qdrant/skills).

## 1. Grounding Agents with Qdrant Skills & MCP

Documentation answers *"how?"*; **Qdrant Skills** (`skills.qdrant.tech`) answer *"when?"* and *"why?"* like a Solutions Architect:

```bash
# Install the live symptom-driven Qdrant Advisor (Claude Code, Cursor, Codex, etc.)
npx skills add qdrant/skills/meta/qdrant-advisor
```

- **Live Skill Search:** `https://skills.qdrant.tech/search?query=<symptom>` traverses hubs (`qdrant-search-quality`, `qdrant-performance-optimization`, `qdrant-multitenancy`, `qdrant-scaling`, `qdrant-monitoring`, `qdrant-edge`).
- **Site Map:** `https://qdrant.tech/llms.txt` (<30KB brief + markdown index rebuilt per release).
- **Bundled `.mcp.json`:** Connects `qdrant-docs` (`https://search.qdrant.tech/mcp`, zero auth: `list_docs`, `search_docs`, `get_page`, `search_snippets`) and `qdrant-cloud` (`https://api.cloud.qdrant.io/mcp`, OAuth cluster/backup management).

## 2. Multi-Stage Retrieval with `query_points()`

Execute ACORN filtered dense retrieval, per-tenant IDF sparse retrieval, global DBSF fusion, and native `FormulaQuery` score boosting in **one network round-trip** (`labs/lab1_query_api.py`):

```python
# https://qdrant.tech/documentation/search/hybrid-queries/
from qdrant_client import models

prefetches = [
    models.Prefetch(
        query=dense_vec, using="dense", filter=tenant_flt,
        params=models.SearchParams(acorn=models.AcornSearchParams(enable=True)),
        limit=50,
    ),
    models.Prefetch(
        query=bm25_vec, using="bm25", filter=tenant_flt,
        params=models.SearchParams(idf=models.IdfCorpusParams(corpus=tenant_flt)),
        limit=50,
    ),
]
res = client.query_points(
    collection_name="agent_demo",
    prefetch=prefetches,
    query=models.FusionQuery(fusion=models.Fusion.DBSF),
    limit=10,
)
```

- **Undersized Prefetch Warning:** Keep `Prefetch.limit` at **2x–10x** the outer `limit` (`20–100` for `limit=10`). Setting `Prefetch.limit == outer limit` starves fusion.
- **Shard Fan-Out Rule:** `Prefetch.limit` runs **per shard**. On 12 shards, `limit=200` forwards up to `2,400` candidates to collection-level fusion.
- **Oracle Ceiling & Relevance Feedback:** Measure `qdrant_workshop.oracle_ceiling()` before buying an external reranker ([Rethink Reranking](https://qdrant.tech/blog/rethink-reranking/)). When the dense retriever itself misses relevant items outside the initial ANN pool, Qdrant's index-native **Relevance Feedback API (`v1.17+`)** distills 3–5 scored seeds into traversal with ~5x lower cost than reranking 25 candidates.

## 3. Self-Correcting Agent Loops with Deterministic QPP

Use `qdrant_workshop.compute_qpp_signals()` ([Predicting Weak Retrieval Without an LLM](https://qdrant.tech/articles/predicting-weak-retrieval/)) to detect weak retrieval **before** LLM synthesis:
- `top_score` below threshold
- Flat `dense_variance` across top results
- Low `dense_sparse_overlap` (Jaccard divergence between semantic and lexical legs)

## 4. Storage, Quantization & Multitenancy (`v1.16`–`v1.20+`)

- **Memory Tiers (`v1.19+`) & `io_uring`:** Explicit `pinned`, `cached`, and `cold` tiers replace legacy `on_disk` / `memmap_threshold`. Enable `storage.performance.io_uring: auto` on Linux (`v1.19+`, automatic on Managed Cloud `v1.20+`) for concurrent cold reads. Monitor per-component RAM via `GET /collections/{name}/memory` (`v1.18+`) and `Slow Request Log` (`v1.16+`).
- **TurboQuant (`v1.19`–`v1.20+`):** Distinguish **datatypes** (`turbo4`, `turbo8`, `turbo16` — replace originals in-place) from **quantization** (`bits4`, `bits8` — keep compressed copy in `pinned` RAM alongside originals). Test quantization **before** shrinking candidate depth ([When Your Collection Outgrows RAM](https://qdrant.tech/documentation/search-tuning/when-your-collection-outgrows-ram/)).
- **Per-Element Nested Indexes (`v1.20+`):** Up to 4x higher QPS on nested object arrays without flat-filter recall loss.
- **Multitenancy (`is_tenant=True`, `payload_m`, `IdfCorpusParams`):** Default to one collection with `is_tenant=True` + per-tenant `IdfCorpusParams` (`v1.19+`, extended to BM25 `text` queries in `v1.20+`). Promote noisy large tenants (~20k+ points) to dedicated shards with **Tiered Multitenancy (`v1.16+`)**.
- **Write-Read Contention (`v1.17.1+`):** Use `prevent_unoptimized=True` (with `wait=False` writes) or `indexed_only=True` to avoid scanning unindexed segments during bulk ingestion.

## 5. Qdrant Engineering Do's & Don'ts

Derived from [`qdrant/skills`](https://github.com/qdrant/skills):

| Do | Don't |
| --- | --- |
| Size `Prefetch.limit` **2x–10x** outer `limit` (`20–100` for `limit=10`). | Set `Prefetch.limit == outer limit` (starves RRF/DBSF fusion). |
| Place `FusionQuery` at the root `QueryRequest.query`. | Nest `FusionQuery` inside `Prefetch` unintentionally (runs shard-locally). |
| Scope filtered sparse/BM25 IDF with `IdfCorpusParams` (`v1.19+`). | Assume payload tenant filters isolate shard-wide IDF statistics. |
| Default to one collection with `is_tenant=True` (promote heavy tenants with Tiered Multitenancy). | Create thousands of per-tenant collections, or set `m=0` if unfiltered queries run. |
| Keep quantized vectors in `pinned` RAM (`turbo8`/`bits8`) and validate recall vs `float32`. | Leave quantized vectors `cold`/`cached` on disk while originals are on disk (disk thrashing). |
| Reduce `default_segment_number` (e.g. `2`) for **throughput**; match CPU cores (e.g. `16`) for **latency**. | Tune segment count in the wrong direction for your bottleneck. |
| Wait for `CollectionStatus.GREEN` (or `prevent_unoptimized=True`), check `Slow Request Log`, and split cold/warm runs. | Blame Qdrant latency while segments are still optimizing or mix cold/warm passes. |
