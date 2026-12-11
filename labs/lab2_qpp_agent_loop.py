"""Lab 2: Retrieval loop gated by deterministic QPP signals.

Docs: https://qdrant.tech/articles/predicting-weak-retrieval/
"""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from qdrant_client import QdrantClient, models
from qdrant_workshop import compute_qpp_signals
from qdrant_workshop.fixtures import (
    connect_client,
    encode_dense,
    encode_sparse,
    ensure_demo_collections,
    resolve_qdrant_url,
)


def _build_filter(tenant_id: str | None, category: str | None) -> models.Filter | None:
    must = []
    if tenant_id:
        must.append(models.FieldCondition(key="tenant_id", match=models.MatchValue(value=tenant_id)))
    if category:
        must.append(models.FieldCondition(key="category", match=models.MatchValue(value=category)))
    return models.Filter(must=must) if must else None


def agentic_retrieve(
    client: QdrantClient,
    collection: str,
    query_text: str,
    tenant_id: str | None = None,
    category: str | None = "scale",
):
    d_vec = encode_dense(query_text)
    s_vec = models.SparseVector(**encode_sparse(query_text))

    # Never relax tenant_id across attempts; only widen depth and drop optional sub-filters.
    plans = [(category, 3), (None, 10)] if category else [(None, 3), (None, 10)]
    for attempt, (cur_category, depth) in enumerate(plans, 1):
        flt = _build_filter(tenant_id, cur_category)
        is_local = type(getattr(client, "_client", None)).__name__ == "QdrantLocal"
        dense_params = None if (is_local or not flt) else models.SearchParams(acorn=models.AcornSearchParams(enable=True))
        sparse_params = models.SearchParams(idf=models.IdfCorpusParams(corpus=flt)) if flt else None

        dense_res = client.query_points(
            collection, query=d_vec, using="dense", query_filter=flt, search_params=dense_params, limit=depth
        )
        sparse_res = client.query_points(
            collection, query=s_vec, using="bm25", query_filter=flt, search_params=sparse_params, limit=depth
        )
        fused_res = client.query_points(
            collection,
            prefetch=[
                models.Prefetch(query=d_vec, using="dense", filter=flt, params=dense_params, limit=depth),
                models.Prefetch(query=s_vec, using="bm25", filter=flt, params=sparse_params, limit=depth),
            ],
            query=models.FusionQuery(fusion=models.Fusion.DBSF),
            limit=5,
            with_payload=True,
        )
        qpp = compute_qpp_signals(
            dense_res.points, sparse_hits=sparse_res.points, fused_hits=fused_res.points, min_top_score=0.55
        )
        print(
            f"Attempt {attempt} (tenant={tenant_id}, category={cur_category}, depth={depth}) "
            f"-> weak={qpp.weak_retrieval}, reasons={qpp.reasons}"
        )
        if not qpp.weak_retrieval:
            return fused_res.points, qpp
    return fused_res.points, qpp


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--url", default=None, help="Qdrant URL (defaults to QDRANT_URL or http://localhost:6333)")
    ap.add_argument("--memory", action="store_true", help="Use Qdrant in-memory mode instead of a server")
    args = ap.parse_args()

    client = connect_client(url=args.url, memory=args.memory)
    try:
        ensure_demo_collections(client, remote=not args.memory)
        pts, report = agentic_retrieve(
            client,
            "agent_demo",
            "rare keyword Modifier.IDF hybrid ranking",
            tenant_id="t_cloud",
            category="scale",
        )
        print("Final top hit:", pts[0].payload["text"] if pts else "none")
        print("Final QPP:", report.to_dict())
    except Exception as exc:
        target = ":memory:" if args.memory else resolve_qdrant_url(args.url)
        print(f"Error running Lab 2 against Qdrant at {target}: {exc}")
        print("Ensure Qdrant is running, or pass --memory.")
        raise SystemExit(1) from exc
    finally:
        client.close()


if __name__ == "__main__":
    main()
