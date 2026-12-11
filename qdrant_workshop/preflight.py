"""Read-only preflight inspection for silent Qdrant hybrid & agentic retrieval failures."""
from dataclasses import asdict, dataclass
import math
from qdrant_client import models


@dataclass(frozen=True)
class Finding:
    """Single deterministic preflight diagnostic finding."""

    code: str
    level: str
    message: str

    def to_dict(self):
        return asdict(self)


def _extract_filter_keys(flt):
    """Collect payload field keys referenced in a Qdrant Filter tree."""
    if flt is None:
        return set()
    keys = set()
    for clause in ("must", "should", "must_not"):
        items = getattr(flt, clause, None) or []
        if not isinstance(items, list):
            items = [items]
        for item in items:
            key = getattr(item, "key", None)
            if key:
                keys.add(key)
            if hasattr(item, "must") or hasattr(item, "should") or hasattr(item, "must_not") or hasattr(item, "min_should"):
                keys |= _extract_filter_keys(item)
            nested = getattr(item, "nested", None)
            if nested is not None and getattr(nested, "filter", None) is not None:
                prefix = getattr(nested, "key", "")
                for sub_key in _extract_filter_keys(nested.filter):
                    keys.add(f"{prefix}.{sub_key}" if prefix else sub_key)
    min_should = getattr(flt, "min_should", None)
    for item in getattr(min_should, "conditions", None) or []:
        key = getattr(item, "key", None)
        if key:
            keys.add(key)
        if hasattr(item, "must") or hasattr(item, "should") or hasattr(item, "must_not") or hasattr(item, "min_should"):
            keys |= _extract_filter_keys(item)
    return keys


def _inspect_collection_health(info, add):
    """Emit readiness and vector config telemetry for an existing collection."""
    status = getattr(info, "status", None)
    if status is not None and status != models.CollectionStatus.GREEN:
        add(
            "optimiser_not_green",
            "warning",
            f"Collection status is {status.value}; background optimisation is running. Wait for GREEN before timing.",
        )
    else:
        add("collection_green", "info", "Collection status is GREEN.")

    vectors_cfg = getattr(info.config.params, "vectors", None)
    if isinstance(vectors_cfg, dict) and vectors_cfg:
        summary = ", ".join(
            f"{k}(dim={v.size}, dist={v.distance.value})" for k, v in sorted(vectors_cfg.items())
        )
        add("dense_vectors_checked", "info", f"Named dense vectors: {summary}.")
    elif vectors_cfg is not None and hasattr(vectors_cfg, "size"):
        add(
            "dense_vectors_checked",
            "info",
            f"Unnamed dense vector: dim={vectors_cfg.size}, dist={vectors_cfg.distance.value}.",
        )

    quant_cfg = getattr(info.config, "quantization_config", None)
    if quant_cfg is not None:
        add("quantization_checked", "info", f"Collection quantization enabled: {type(quant_cfg).__name__}.")
    else:
        add("quantization_checked", "info", "Collection quantization: none (full precision).")


def preflight_hybrid_search(
    client,
    collection_name,
    sparse_vector_name,
    query_request=None,
    bm25_avg_len=None,
    measured_avg_len=None,
    labeled_query_count=None,
    expects_idf=True,
    drift_threshold=0.15,
):
    """Inspect a Qdrant collection and QueryRequest read-only.

    Never marks missing inputs as verified. Connection errors propagate.
    """
    if not 0 <= drift_threshold < 1:
        raise ValueError("drift_threshold must be in [0, 1)")
    for name, value in [("bm25_avg_len", bm25_avg_len), ("measured_avg_len", measured_avg_len)]:
        if value is not None and (not math.isfinite(value) or value <= 0):
            raise ValueError(f"{name} must be finite and positive")
    if labeled_query_count is not None and (
        isinstance(labeled_query_count, bool)
        or not isinstance(labeled_query_count, int)
        or labeled_query_count < 0
    ):
        raise ValueError("labeled_query_count must be a nonnegative integer")

    findings = []

    def add(code, level, message):
        findings.append(Finding(code, level, message))

    info = client.get_collection(collection_name)
    _inspect_collection_health(info, add)

    sparse = info.config.params.sparse_vectors or {}
    params = sparse.get(sparse_vector_name)
    if params is None:
        add("sparse_missing", "error", f"No sparse vector named {sparse_vector_name!r}.")
    elif expects_idf and params.modifier != models.Modifier.IDF:
        add("idf_missing", "error", "This encoder expects server-side IDF but it is unset.")
    elif not expects_idf and params.modifier == models.Modifier.IDF:
        add("idf_double_weight", "warning", "Server IDF is enabled for an encoder declared to include IDF.")
    else:
        add("idf_checked", "info", "Sparse IDF setting matches the declared encoder expectation.")

    if bm25_avg_len is None or measured_avg_len is None:
        add(
            "avg_len_unverified",
            "warning",
            "Supply both encoder avg_len and measured tokenized corpus mean; neither is readable from collection config.",
        )
    else:
        drift = abs(bm25_avg_len - measured_avg_len) / measured_avg_len
        add(
            "avg_len_drift" if drift > drift_threshold else "avg_len_checked",
            "warning" if drift > drift_threshold else "info",
            f"avg_len relative drift={drift:.2%}; threshold={drift_threshold:.0%}. Inputs supplied by caller.",
        )

    if query_request is None:
        add("query_unverified", "warning", "No request supplied; fusion placement, thresholds, and filters are unverified.")
    else:
        payload_schema = getattr(info, "payload_schema", None) or {}
        vectors_cfg = getattr(info.config.params, "vectors", None)
        dense_dims = {}
        if isinstance(vectors_cfg, dict):
            dense_dims = {name: cfg.size for name, cfg in vectors_cfg.items() if hasattr(cfg, "size")}
        elif vectors_cfg is not None and hasattr(vectors_cfg, "size"):
            dense_dims = {None: vectors_cfg.size}
        known_vectors = set(dense_dims.keys()) | set(sparse.keys())
        filter_keys = set()

        def _extract_dense_vec(q):
            if isinstance(q, list) and q and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in q):
                return q
            if isinstance(q, models.NearestQuery) and isinstance(getattr(q, "nearest", None), list):
                vec = q.nearest
                if vec and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in vec):
                    return vec
            return None

        def walk(node, path, depth, parent_query=None):
            query = getattr(node, "query", None)
            fused = isinstance(query, (models.FusionQuery, models.RrfQuery))
            if fused and depth:
                if depth == 1 and isinstance(parent_query, models.FormulaQuery):
                    add(
                        "rescore_nested_fusion",
                        "info",
                        f"{path}.query fuses candidates before root FormulaQuery rescoring; on a sharded server, prefetch fusion runs per shard.",
                    )
                else:
                    add(
                        "nested_fusion",
                        "warning",
                        f"{path}.query fuses inside prefetch; on a sharded server this runs per shard.",
                    )
            if fused and getattr(node, "score_threshold", None) is not None:
                add(
                    "fusion_threshold",
                    "warning",
                    f"{path}.score_threshold applies to fused scores, not dense similarity; validate on labels.",
                )
            node_using = getattr(node, "using", None)
            if node_using is not None and known_vectors and node_using not in known_vectors:
                add(
                    "unknown_vector_name",
                    "error",
                    f"{path}.using={node_using!r} does not exist in collection {collection_name!r}.",
                )
            dense_vec = _extract_dense_vec(query)
            if dense_vec is not None and node_using in dense_dims:
                expected_dim = dense_dims[node_using]
                if len(dense_vec) != expected_dim:
                    add(
                        "dense_dim_mismatch",
                        "error",
                        f"{path}.query dense vector has dim={len(dense_vec)}, expected {expected_dim} for {node_using or 'default'!r}.",
                    )
            flt = getattr(node, "filter", None)
            if flt is not None:
                filter_keys.update(_extract_filter_keys(flt))
            children = getattr(node, "prefetch", None) or []
            if not isinstance(children, list):
                children = [children]
            outer_limit = getattr(node, "limit", None)
            effective_outer = outer_limit if outer_limit is not None else 10
            for index, child in enumerate(children):
                if fused:
                    child_limit = getattr(child, "limit", None)
                    if child_limit is not None and child_limit < effective_outer * 2:
                        add(
                            "undersized_prefetch_limit",
                            "warning",
                            f"{path}.prefetch[{index}].limit ({child_limit}) < 2x outer limit ({effective_outer}); fusion needs 2x-10x surplus candidates.",
                        )
                child_using = getattr(child, "using", None)
                child_filter = getattr(child, "filter", None)
                if child_using == sparse_vector_name and child_filter is not None:
                    child_params = getattr(child, "params", None)
                    if getattr(child_params, "idf", None) is None:
                        add(
                            "unscoped_tenant_idf",
                            "warning",
                            f"{path}.prefetch[{index}] filters sparse vector {sparse_vector_name!r} without params.idf=IdfCorpusParams(...); IDF defaults to shard-wide.",
                        )
                walk(child, f"{path}.prefetch[{index}]", depth + 1, parent_query=query)

        walk(query_request, "request", 0)
        is_local = type(getattr(client, "_client", None)).__name__ == "QdrantLocal"
        if filter_keys and is_local:
            add(
                "filter_index_unverified",
                "info",
                f"Query filters on {', '.join(sorted(filter_keys))}; Qdrant local mode ignores payload indexes—verify against server Qdrant.",
            )
        else:
            unindexed = sorted(k for k in filter_keys if k not in payload_schema)
            if unindexed:
                add(
                    "unindexed_filter_field",
                    "warning",
                    f"Query filters on unindexed payload field(s): {', '.join(unindexed)}. Add payload indexes (or is_tenant=True).",
                )
        add(
            "query_checked",
            "info",
            "Inspected the supplied request recursively; verify production sends the identical structure.",
        )

    if labeled_query_count is None:
        add("labels_unverified", "warning", "Labeled query count was not supplied.")
    elif labeled_query_count < 50:
        add(
            "few_labels",
            "warning",
            f"Only {labeled_query_count} labeled queries. Small-sample heuristic only; use held-out queries and bootstrap CIs.",
        )
    else:
        add(
            "labels_counted",
            "info",
            f"{labeled_query_count} labeled queries; count alone does not establish statistical power.",
        )
    return findings
