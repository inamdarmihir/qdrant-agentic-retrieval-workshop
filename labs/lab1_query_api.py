"""Lab 1: Multi-stage Qdrant Query API (ACORN + per-tenant IDF + DBSF + FormulaQuery).

Docs:
  - Hybrid Queries: https://qdrant.tech/documentation/search/hybrid-queries/
  - Multitenancy:   https://qdrant.tech/documentation/manage-data/multitenancy/
  - Score Boosting: https://qdrant.tech/documentation/search/search-relevance/#score-boosting
"""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from qdrant_client import QdrantClient, models
from qdrant_workshop.fixtures import (
    connect_client,
    encode_dense,
    encode_sparse,
    ensure_demo_collections,
    resolve_qdrant_url,
)


def hybrid_query(
    client: QdrantClient,
    collection: str,
    query_text: str,
    tenant_id: str,
    limit: int = 3,
    boost_recency: bool = False,
):
    tenant_filter = models.Filter(
        must=[models.FieldCondition(key="tenant_id", match=models.MatchValue(value=tenant_id))]
    )
    prefetches = [
        # Filtered dense search with ACORN enabled for tight metadata filters (v1.16+)
        models.Prefetch(
            query=encode_dense(query_text),
            using="dense",
            filter=tenant_filter,
            params=models.SearchParams(acorn=models.AcornSearchParams(enable=True)),
            limit=10,
        ),
        # Sparse BM25 with per-tenant IDF statistics scoped to tenant_filter (v1.19+)
        models.Prefetch(
            query=models.SparseVector(**encode_sparse(query_text)),
            using="bm25",
            filter=tenant_filter,
            params=models.SearchParams(idf=models.IdfCorpusParams(corpus=tenant_filter)),
            limit=10,
        ),
    ]

    if not boost_recency:
        # 2-stage: parallel dense+sparse prefetches -> global root DBSF fusion
        return client.query_points(
            collection_name=collection,
            prefetch=prefetches,
            query=models.FusionQuery(fusion=models.Fusion.DBSF),
            limit=limit,
            with_payload=True,
        )

    # 3-stage in one round-trip: fuse with DBSF, then apply native exponential recency decay
    return client.query_points(
        collection_name=collection,
        prefetch=[
            models.Prefetch(
                prefetch=prefetches,
                query=models.FusionQuery(fusion=models.Fusion.DBSF),
                limit=max(limit * 2, 10),
            )
        ],
        query=models.FormulaQuery(
            formula=models.SumExpression(
                sum=[
                    "$score",
                    models.MultExpression(
                        mult=[
                            0.25,
                            models.ExpDecayExpression(
                                exp_decay=models.DecayParamsExpression(
                                    x="age_days", target=0.0, scale=10.0, midpoint=0.5
                                )
                            ),
                        ]
                    ),
                ]
            )
        ),
        limit=limit,
        with_payload=True,
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--url", default=None, help="Qdrant URL (defaults to QDRANT_URL or http://localhost:6333)")
    ap.add_argument("--memory", action="store_true", help="Use Qdrant in-memory mode instead of a server")
    ap.add_argument("--boost-recency", action="store_true", help="Add Stage-3 FormulaQuery exponential decay")
    args = ap.parse_args()

    client = connect_client(url=args.url, memory=args.memory)
    try:
        ensure_demo_collections(client, remote=not args.memory)
        res = hybrid_query(
            client,
            "agent_demo",
            "rare keyword Modifier.IDF hybrid ranking",
            tenant_id="t_cloud",
            boost_recency=args.boost_recency,
        )
        for rank, pt in enumerate(res.points, 1):
            print(f"{rank}. id={pt.id} score={pt.score:.4f} | {pt.payload['text']}")
    except Exception as exc:
        target = ":memory:" if args.memory else resolve_qdrant_url(args.url)
        print(f"Error running Lab 1 against Qdrant at {target}: {exc}")
        print("Ensure Qdrant is running, or pass --memory.")
        raise SystemExit(1) from exc
    finally:
        client.close()


if __name__ == "__main__":
    main()
