"""Lab 1: Canonical Qdrant Query API (multi-stage Prefetch + root DBSF + tenant filter).

Docs:
  - Hybrid Queries: https://qdrant.tech/documentation/concepts/hybrid-queries/
  - Multitenancy:   https://qdrant.tech/documentation/guides/multiple-partitions/
"""
import argparse
import os
from qdrant_client import QdrantClient, models
from labs.lab0_seed import encode_dense, encode_sparse, seed_collections


def hybrid_query(client: QdrantClient, collection: str, query_text: str, tenant_id: str, limit: int = 3):
    tenant_filter = models.Filter(
        must=[models.FieldCondition(key="tenant_id", match=models.MatchValue(value=tenant_id))]
    )
    # https://qdrant.tech/documentation/concepts/hybrid-queries/
    return client.query_points(
        collection_name=collection,
        prefetch=[
            models.Prefetch(query=encode_dense(query_text), using="dense", filter=tenant_filter, limit=10),
            models.Prefetch(
                query=models.SparseVector(**encode_sparse(query_text)),
                using="bm25",
                filter=tenant_filter,
                limit=10,
            ),
        ],
        # Root fusion runs ONCE globally after shards merge:
        query=models.FusionQuery(fusion=models.Fusion.DBSF),
        limit=limit,
        with_payload=True,
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--url", default=os.environ.get("QDRANT_URL", "http://localhost:6333"))
    ap.add_argument("--memory", action="store_true")
    args = ap.parse_args()

    client = QdrantClient(":memory:") if args.memory else QdrantClient(url=args.url, api_key=os.environ.get("QDRANT_API_KEY"))
    try:
        if args.memory:
            seed_collections(client, remote=False)
        res = hybrid_query(client, "agent_demo", "rare keyword Modifier.IDF hybrid ranking", tenant_id="t_cloud")
        for rank, pt in enumerate(res.points, 1):
            print(f"{rank}. id={pt.id} score={pt.score:.4f} | {pt.payload['text']}")
    finally:
        client.close()


if __name__ == "__main__":
    main()
