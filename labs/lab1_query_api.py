"""Lab 1: Multi-stage Prefetch + root DBSF fusion + tenant_id filter via query_points().

Docs:
  - Hybrid Queries: https://qdrant.tech/documentation/concepts/hybrid-queries/
  - Multitenancy:   https://qdrant.tech/documentation/guides/multiple-partitions/
"""
import argparse
from qdrant_client import QdrantClient, models
from qdrant_workshop.fixtures import connect_client, encode_dense, encode_sparse, seed_collections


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
        # Root fusion runs once globally after shards merge.
        query=models.FusionQuery(fusion=models.Fusion.DBSF),
        limit=limit,
        with_payload=True,
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--url", default=None, help="Qdrant URL (defaults to QDRANT_URL or http://localhost:6333)")
    ap.add_argument("--memory", action="store_true", help="Use Qdrant in-memory mode instead of a server")
    args = ap.parse_args()

    client = connect_client(url=args.url, memory=args.memory)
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
