"""Lab 2: Retrieval loop gated by deterministic QPP signals.

Docs: https://qdrant.tech/articles/predicting-weak-retrieval/
"""
import argparse
from qdrant_client import QdrantClient, models
from qdrant_workshop import compute_qpp_signals
from qdrant_workshop.fixtures import connect_client, encode_dense, encode_sparse, seed_collections


def agentic_retrieve(client: QdrantClient, collection: str, query_text: str, tenant_id: str | None = None):
    d_vec = encode_dense(query_text)
    s_vec = models.SparseVector(**encode_sparse(query_text))

    for attempt, (cur_tenant, depth) in enumerate([(tenant_id, 3), (None, 10)], 1):
        flt = (
            models.Filter(must=[models.FieldCondition(key="tenant_id", match=models.MatchValue(value=cur_tenant))])
            if cur_tenant
            else None
        )
        dense_res = client.query_points(collection, query=d_vec, using="dense", query_filter=flt, limit=depth)
        sparse_res = client.query_points(collection, query=s_vec, using="bm25", query_filter=flt, limit=depth)
        fused_res = client.query_points(
            collection,
            prefetch=[
                models.Prefetch(query=d_vec, using="dense", filter=flt, limit=depth),
                models.Prefetch(query=s_vec, using="bm25", filter=flt, limit=depth),
            ],
            query=models.FusionQuery(fusion=models.Fusion.DBSF),
            limit=5,
            with_payload=True,
        )
        qpp = compute_qpp_signals(
            dense_res.points, sparse_hits=sparse_res.points, fused_hits=fused_res.points, min_top_score=0.55
        )
        print(f"Attempt {attempt} (tenant={cur_tenant}, depth={depth}) -> weak={qpp.weak_retrieval}, reasons={qpp.reasons}")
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
        if args.memory:
            seed_collections(client, remote=False)
        pts, report = agentic_retrieve(client, "agent_demo", "qpp dense_variance overlap mcp", tenant_id="t_cloud")
        print("Final top hit:", pts[0].payload["text"] if pts else "none")
        print("Final QPP:", report.to_dict())
    finally:
        client.close()


if __name__ == "__main__":
    main()
