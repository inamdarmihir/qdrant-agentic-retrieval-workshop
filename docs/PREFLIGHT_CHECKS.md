# Preflight Checks Reference

`qdrant-preflight check` inspects a live Qdrant collection and an optional serialized `QueryRequest` **read-only**. Every finding emits a `code`, `level` (`info`, `warning`, or `error`), and message. Missing inputs stay explicitly unverified—never reported as a clean pass.

| Code | Default Level | What it checks | Why it matters in Qdrant | Fix |
| --- | --- | --- | --- | --- |
| `collection_green` | `info` | `info.status == GREEN` | Confirms background segment/HNSW optimisation finished | — |
| `optimiser_not_green` | `warning` | `info.status != GREEN` | Timing before `GREEN` measures background indexing queues, not search | Poll `client.get_collection(name).status == CollectionStatus.GREEN` |
| `dense_vectors_checked` | `info` | `config.params.vectors` | Records dense dimension & distance metric in `check.json` | — |
| `quantization_checked` | `info` | `config.quantization_config` | Records quantization posture (`none` vs active method) | Validate recall vs `float32` baseline before shipping quantization |
| `sparse_missing` | `error` | Named sparse vector presence | Missing vector name skips or breaks the sparse leg | Create collection with `sparse_vectors_config={name: SparseVectorParams(...)}` |
| `unknown_vector_name` | `error` | `QueryRequest.using` / `Prefetch.using` exists on collection | Unknown vector names trigger HTTP 400 at runtime | Match `using` to the collection's configured dense/sparse names |
| `dense_dim_mismatch` | `error` | Inline dense query vector length vs `VectorParams.size` | Dimension mismatches fail at query time | Re-embed or align query vector dimension with collection config |
| `idf_missing` | `error` | `params.modifier == Modifier.IDF` (`expects_idf=True`) | Without server IDF, common tokens drown rare keywords while results still return | Set `modifier=models.Modifier.IDF` on the sparse vector config |
| `idf_double_weight` | `warning` | `params.modifier == Modifier.IDF` with `--encoder-includes-idf` | Double-weighting SPLADE/pre-weighted sparse vectors skews term weights | Set `modifier=models.Modifier.NONE` or drop `--encoder-includes-idf` |
| `avg_len_unverified` | `warning` | Missing `--bm25-avg-len` or `--measured-avg-len` | Qdrant config does not store your client encoder's `avg_len` | Pass both `--bm25-avg-len` and `--measured-avg-len` |
| `avg_len_drift` | `warning` | `abs(bm25_avg_len - measured_avg_len) / measured_avg_len > 0.15` | Corpus grew while BM25 length normalisation stayed stale | Recompute tokenized mean length and update encoder config |
| `rescore_nested_fusion` | `info` | `FusionQuery` / `RrfQuery` at `depth=1` under root `FormulaQuery` | Valid Stage-2/3 rescore pattern; note prefetch fusion executes per shard on distributed clusters | Keep `Prefetch.limit` sized 2x–10x to avoid shard-level candidate starvation |
| `nested_fusion` | `warning` | `FusionQuery` / `RrfQuery` nested inside `Prefetch` (not direct `FormulaQuery` rescore) | On multi-shard collections, nested fusion runs **per shard** instead of globally | Move `FusionQuery` to root `QueryRequest.query` unless shard-local fusion is deliberate |
| `undersized_prefetch_limit` | `warning` | Child `Prefetch.limit < 2 * outer limit` under `FusionQuery` | Starves RRF/DBSF fusion of candidate overlap | Set `Prefetch.limit` to `2x–10x` outer `limit` (e.g., `20–100` for `limit=10`) |
| `unscoped_tenant_idf` | `warning` | Filtered sparse `Prefetch` missing `params.idf` | IDF stats default to shard-wide across all tenants | Set `params=SearchParams(idf=IdfCorpusParams(corpus=tenant_filter))` (`v1.19+`) |
| `fusion_threshold` | `warning` | `score_threshold` on a fused query | Cosine similarity (`0.0–1.0`) and RRF/DBSF scores are different scales | Calibrate thresholds separately on labeled dev queries |
| `unindexed_filter_field` | `warning` | Filter keys missing from `info.payload_schema` (server Qdrant) | Unindexed filter fields fall back to full scans | Call `client.create_payload_index(...)` (use `is_tenant=True` for `tenant_id`) |
| `filter_index_unverified` | `info` | Filters used against `QdrantLocal` (`:memory:` / local disk) | Local Python mode ignores payload indexes | Verify payload indexes against Docker or Qdrant Cloud |
| `query_unverified` | `warning` | `--request` omitted | Cannot inspect fusion placement, thresholds, or filters | Pass `--request path/to/query_request.json` |
| `labels_unverified` | `warning` | `--labeled-query-count` / `--queries` omitted | Cannot verify minimum evaluation sample size | Pass `--labeled-query-count` or `--queries` |
| `few_labels` | `warning` | `labeled_query_count < 50` | Small query sets produce noisy tuning decisions | Collect ≥50 dev + separate held-out queries and report bootstrap CIs |

## Exit Codes (Traffic Light)

- **`0` (Green Light — Go):** Zero `error` findings (and zero `warning` findings when `--strict` is set). Safe to tune search!
- **`2` (Red Light — Stop):** At least one `error` finding (or `warning` under `--strict`), stopping the agent before tuning on broken defaults.
