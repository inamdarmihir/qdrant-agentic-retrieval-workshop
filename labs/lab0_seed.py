"""Lab 0: Seed disposable workshop collections and JSON artifacts in <2 seconds (zero downloads).

Creates:
  - agent_demo         (healthy: dense + bm25 with Modifier.IDF + tenant_id is_tenant index)
  - agent_demo_broken  (missing Modifier.IDF to demonstrate preflight exit code 2)
  - labs/artifacts/{my-request.json,bad-nested-fusion.json,dev.json,heldout.json}
"""
import argparse
import json
import math
import os
from pathlib import Path
from qdrant_client import QdrantClient, models

DOCS = [
    ("1", "t_cloud", "Qdrant Query API uses Prefetch and root FusionQuery DBSF for global hybrid ranking."),
    ("2", "t_cloud", "Set Modifier.IDF on sparse BM25 vectors so rare domain terms keep strong weight."),
    ("3", "t_cloud", "Wait for collection status GREEN after bulk upsert before measuring search latency."),
    ("4", "t_cloud", "Qdrant 1.20 introduces turbo8 and turbo16 quantization to shrink RAM up to 4x."),
    ("5", "t_cloud", "Use is_tenant=True payload indexes to partition multi-agent collections on Kubernetes."),
    ("6", "t_agent", "Query Performance Prediction checks top_score, dense_variance, and dense-sparse overlap."),
    ("7", "t_agent", "Never nest FusionQuery inside Prefetch unless shard-local fusion is deliberate."),
    ("8", "t_agent", "Tune candidate depth on dev queries and evaluate the frozen winner once on held-out."),
    ("9", "t_agent", "Qdrant MCP servers connect coding agents to live docs, Cloud OAuth, and semantic memory."),
    ("10", "t_agent", "Per-element nested payload indexes accelerate complex filters up to 4x QPS."),
]

VOCAB = sorted({w.strip(".,():").lower() for _, _, txt in DOCS for w in txt.split()})
TOKEN_TO_ID = {tok: idx for idx, tok in enumerate(VOCAB)}
DENSE_DIM = 8

TOPIC_AXES = [
    ("query", "prefetch", "fusion", "dbsf", "rrf", "hybrid"),
    ("idf", "bm25", "sparse", "modifier", "rare"),
    ("green", "status", "latency", "optimiser", "cold", "warm"),
    ("turbo8", "turbo16", "quantization", "ram", "memory"),
    ("tenant", "is_tenant", "kubernetes", "filter", "payload", "nested"),
    ("qpp", "top_score", "dense_variance", "overlap", "agent", "mcp"),
    ("dev", "held-out", "depth", "candidate", "benchmark"),
    ("docs", "mcp", "memory", "connect", "index"),
]


def encode_dense(text: str) -> list[float]:
    words = {w.strip(".,():").lower() for w in text.split()}
    vec = [0.05] * DENSE_DIM
    for axis, keys in enumerate(TOPIC_AXES):
        vec[axis] += float(sum(1 for k in keys if k in words))
    norm = math.sqrt(sum(v * v for v in vec))
    return [round(v / norm, 6) for v in vec]


def encode_sparse(text: str) -> dict:
    counts = {}
    for raw in text.split():
        tok = raw.strip(".,():").lower()
        if tok in TOKEN_TO_ID:
            tid = TOKEN_TO_ID[tok]
            counts[tid] = counts.get(tid, 0.0) + 1.0
    items = sorted(counts.items())
    return {"indices": [k for k, _ in items], "values": [v for _, v in items]}


def build_artifacts(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    sample_dense = encode_dense("hybrid query prefetch dbsf fusion")
    sample_sparse = encode_sparse("hybrid query prefetch dbsf fusion")

    good_req = models.QueryRequest(
        prefetch=[
            models.Prefetch(
                query=sample_dense,
                using="dense",
                filter=models.Filter(
                    must=[models.FieldCondition(key="tenant_id", match=models.MatchValue(value="t_cloud"))]
                ),
                limit=5,
            ),
            models.Prefetch(
                query=models.SparseVector(**sample_sparse),
                using="bm25",
                filter=models.Filter(
                    must=[models.FieldCondition(key="tenant_id", match=models.MatchValue(value="t_cloud"))]
                ),
                limit=5,
            ),
        ],
        query=models.FusionQuery(fusion=models.Fusion.DBSF),
        limit=5,
    )
    (out_dir / "my-request.json").write_text(good_req.model_dump_json(indent=2) + "\n")

    bad_req = models.QueryRequest(
        prefetch=[
            models.Prefetch(
                query=models.FusionQuery(fusion=models.Fusion.RRF),
                prefetch=[models.Prefetch(query=sample_dense, using="dense", limit=5)],
                score_threshold=0.7,
                limit=5,
            )
        ],
        query=models.FusionQuery(fusion=models.Fusion.DBSF),
        limit=5,
    )
    (out_dir / "bad-nested-fusion.json").write_text(bad_req.model_dump_json(indent=2) + "\n")

    dev_queries = [
        {"id": "dev-1", "dense": encode_dense("prefetch fusion dbsf"), "sparse": encode_sparse("prefetch fusion dbsf"), "qrels": {"1": 1, "7": 1}},
        {"id": "dev-2", "dense": encode_dense("modifier idf sparse bm25"), "sparse": encode_sparse("modifier idf sparse bm25"), "qrels": {"2": 1}},
        {"id": "dev-3", "dense": encode_dense("turbo8 quantization ram"), "sparse": encode_sparse("turbo8 quantization ram"), "qrels": {"4": 1}},
    ]
    heldout_queries = [
        {"id": "held-1", "dense": encode_dense("status green latency"), "sparse": encode_sparse("status green latency"), "qrels": {"3": 1}},
        {"id": "held-2", "dense": encode_dense("is_tenant kubernetes filter"), "sparse": encode_sparse("is_tenant kubernetes filter"), "qrels": {"5": 1}},
        {"id": "held-3", "dense": encode_dense("qpp dense_variance mcp"), "sparse": encode_sparse("qpp dense_variance mcp"), "qrels": {"6": 1, "9": 1}},
    ]
    (out_dir / "dev.json").write_text(json.dumps(dev_queries, indent=2) + "\n")
    (out_dir / "heldout.json").write_text(json.dumps(heldout_queries, indent=2) + "\n")


def seed_collections(client: QdrantClient, remote: bool) -> None:
    points = [
        models.PointStruct(
            id=int(pid),
            vector={"dense": encode_dense(txt), "bm25": models.SparseVector(**encode_sparse(txt))},
            payload={"tenant_id": tenant, "text": txt},
        )
        for pid, tenant, txt in DOCS
    ]
    for name, modifier in [("agent_demo", models.Modifier.IDF), ("agent_demo_broken", models.Modifier.NONE)]:
        if client.collection_exists(name):
            client.delete_collection(name)
        client.create_collection(
            collection_name=name,
            vectors_config={"dense": models.VectorParams(size=DENSE_DIM, distance=models.Distance.COSINE)},
            sparse_vectors_config={"bm25": models.SparseVectorParams(modifier=modifier)},
        )
        if remote and name == "agent_demo":
            client.create_payload_index(
                collection_name=name,
                field_name="tenant_id",
                field_schema=models.KeywordIndexParams(type=models.KeywordIndexType.KEYWORD, is_tenant=True),
            )
        client.upsert(collection_name=name, points=points, wait=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--url", default=os.environ.get("QDRANT_URL", "http://localhost:6333"))
    ap.add_argument("--memory", action="store_true", help="Use Qdrant in-memory mode instead of a server")
    args = ap.parse_args()

    artifacts = Path(__file__).parent / "artifacts"
    build_artifacts(artifacts)
    print(f"Wrote lab artifacts to {artifacts}")

    client = QdrantClient(":memory:") if args.memory else QdrantClient(url=args.url, api_key=os.environ.get("QDRANT_API_KEY"))
    try:
        seed_collections(client, remote=not args.memory)
        print("Seeded collections: agent_demo (healthy) and agent_demo_broken (missing Modifier.IDF)")
    finally:
        client.close()


if __name__ == "__main__":
    main()
