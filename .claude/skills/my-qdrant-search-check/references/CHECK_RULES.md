# Qdrant Preflight Error Recovery Reference

Load this file only when `scripts/verify_search.py` or `qdrant-preflight` reports a finding.

| Finding Code | Root Cause | Concrete Fix |
| --- | --- | --- |
| `idf_missing` | Sparse BM25 created with `Modifier.NONE` | Recreate sparse vector config with `models.SparseVectorParams(modifier=models.Modifier.IDF)` |
| `nested_fusion` | `FusionQuery` nested inside `Prefetch` | Move `FusionQuery(fusion=Fusion.DBSF)` to top-level `client.query_points(..., query=...)` |
| `undersized_prefetch_limit` | `Prefetch.limit < 2x` outer `limit` | Increase each `Prefetch.limit` to `2x–10x` outer `limit` |
| `unscoped_tenant_idf` | Filtered sparse search uses shard-wide IDF | Pass `params=models.SearchParams(idf=models.IdfCorpusParams(corpus=tenant_filter))` |
| `unindexed_filter_field` | Filtered payload field lacks payload index | Call `client.create_payload_index(..., is_tenant=True)` for `tenant_id` |
