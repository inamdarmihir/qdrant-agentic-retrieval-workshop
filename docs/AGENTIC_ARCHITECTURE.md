# Qdrant Agentic Retrieval Architecture

A production playbook for building self-correcting Qdrant retrieval systems and grounding coding agents.

## 1. Ground Coding Agents in Live Qdrant Entry Points

Do not let coding agents rely on stale training weights (which frequently hallucinate deprecated `client.search()` calls). Ground them with:

| Entry Point | URL | Purpose |
| --- | --- | --- |
| **Site Map** | `https://qdrant.tech/llms.txt` | Under-30KB brief + markdown index rebuilt on every release |
| **Markdown Endpoint** | `https://search.qdrant.tech/md/documentation?q=...` | Clean markdown pages ready for agent context windows |
| **Agent Skills** | `https://skills.qdrant.tech/` | Symptom-indexed skills (`qdrant-advisor`) for latency, memory, and relevance |
| **MCP Servers** | `https://search.qdrant.tech/mcp` | Live Docs MCP (zero auth), Cloud MCP (OAuth), and `mcp-server-qdrant` (semantic memory) |

## 2. Multi-Stage Retrieval with `query_points()`

Execute dense retrieval, sparse BM25 (`Modifier.IDF`), tenant filtering, and global score fusion in **one network round-trip**:

```python
# https://qdrant.tech/documentation/concepts/hybrid-queries/
from qdrant_client import models

res = client.query_points(
    collection_name="agent_demo",
    prefetch=[
        models.Prefetch(query=dense_vec, using="dense", filter=tenant_flt, limit=100),
        models.Prefetch(query=bm25_vec,  using="bm25",  filter=tenant_flt, limit=100),
    ],
    # Root fusion runs ONCE globally across shards
    query=models.FusionQuery(fusion=models.Fusion.DBSF),
    limit=10,
)
```

### Shard Fan-Out & Reranker Oracle Ceiling

- `limit` inside `Prefetch` applies **per shard**. On 12 shards, `limit=200` forwards up to `2,400` candidates to collection-level fusion.
- Before paying for an external cross-encoder reranker, compute `qdrant_workshop.oracle_ceiling(candidate_ids, relevance, k=10)`: score the retrieved candidates as if perfectly ordered. Only add a reranker if `oracle_ceiling - current_ndcg` is substantial and survives held-out testing ([Rethink Reranking](https://qdrant.tech/blog/rethink-reranking/) · [Candidate Depth](https://qdrant.tech/documentation/search-tuning/candidate-depth/)).

## 3. Self-Correcting Agent Loops with Deterministic QPP

An LLM cannot fix missing retrieval context by reasoning harder. Use `qdrant_workshop.compute_qpp_signals()` ([Predicting Weak Retrieval Without an LLM](https://qdrant.tech/articles/predicting-weak-retrieval/)) to flag weak retrieval **before** LLM synthesis:

1. `top_score` below confidence floor
2. Flat `dense_variance` across top results
3. Low `dense_sparse_overlap` (Jaccard divergence between semantic and lexical legs)

When `weak_retrieval=True`, the agent loop (`labs/lab2_qpp_agent_loop.py`) rewrites the query, widens `Prefetch` depth, relaxes overly narrow metadata filters, or escalates to a reranker.

## 4. Cloud-Native Scale & Storage Levers (Qdrant v1.19–v1.20+)

- **Memory Tiers (`v1.19+`):** Explicit `memory` tiers (`pinned`, `cached`, `cold`) replace legacy `on_disk` / `memmap_threshold`.
- **Quantization (`v1.20+`):** `turbo8` and `turbo16` hold vectors in 1/4 or 1/2 of `float32` space within ~10% of `float32` latency. Always test quantization **before** shrinking candidate depth ([Outgrows RAM](https://qdrant.tech/documentation/search-tuning/outgrows-ram/)).
- **Per-Element Nested Indexes (`v1.20+`):** Up to 4x higher QPS on nested object arrays without flat-filter recall loss.
- **Tenant-Aware HNSW (`is_tenant=True`):** Partition multi-agent or multi-customer workloads inside a single Kubernetes Qdrant collection instead of managing thousands of collections ([Multitenancy Guide](https://qdrant.tech/documentation/guides/multiple-partitions/)).

## 5. Framework Integrations

Wire `qdrant_client` + `preflight_hybrid_search` + `compute_qpp_signals` into **LangGraph**, **Pydantic AI**, **CrewAI**, or **LlamaIndex** ([Qdrant Frameworks](https://qdrant.tech/documentation/frameworks/)).
