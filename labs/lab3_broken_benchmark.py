"""Lab 3 (Pair Debugging Exercise): Spot the 6 flaws (# A through # F)."""
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from qdrant_client import QdrantClient, models
from qdrant_workshop import ndcg
from qdrant_workshop.fixtures import encode_dense


def make_fake_texts(n):
    return [f"synthetic document {i} about retrieval" for i in range(n)]


def run_broken():
    client = QdrantClient(":memory:")
    client.create_collection("bench", vectors_config=models.VectorParams(size=8, distance=models.Distance.COSINE))

    docs = make_fake_texts(100)                                           # A
    points = [models.PointStruct(id=i, vector=encode_dense(t)) for i, t in enumerate(docs)]
    client.upsert("bench", points)

    queries = ["retrieval document 1", "retrieval document 2", "retrieval document 3"]
    qrels = {q: {"0": 1, "1": 1} for q in queries}

    t0 = time.time()                                                     # B
    for q in queries:                                                    # C
        client.query_points("bench", query=encode_dense(q), limit=10)
    print("latency_ms:", (time.time() - t0) / len(queries) * 1000)       # D

    dev = heldout = queries                                              # E
    configs = [5, 10]
    best = max(configs, key=lambda lim: sum(
        ndcg([str(p.id) for p in client.query_points("bench", query=encode_dense(q), limit=lim).points], qrels[q])
        for q in dev
    ) / len(dev))
    heldout_score = sum(
        ndcg([str(p.id) for p in client.query_points("bench", query=encode_dense(q), limit=best).points], qrels[q])
        for q in heldout
    ) / len(heldout)
    print(f"best_limit={best} heldout_ndcg={heldout_score:.4f}")         # F
    client.close()


if __name__ == "__main__":
    run_broken()
