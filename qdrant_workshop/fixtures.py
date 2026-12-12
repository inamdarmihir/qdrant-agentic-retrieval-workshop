"""Real industry dataset seeding and offline hybrid vectorization for the workshop lab.

Datasets:
  - data/qdrant_docs_real.json: Verbatim passages from official Qdrant v1.20+ docs
    (https://qdrant.tech/documentation/) across multi-tenant collections.
  - data/scifact_sample.json: Real PubMed abstracts & human claim judgments from
    BEIR SciFact (https://huggingface.co/datasets/mteb/scifact).
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
from pathlib import Path

import numpy as np
from qdrant_client import QdrantClient, models

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DENSE_DIM = 128
_TOKEN_RE = re.compile(r"[a-z0-9_]+")
_STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does",
    "for", "from", "has", "have", "if", "in", "into", "is", "it", "its",
    "may", "might", "no", "not", "of", "on", "or", "that", "the", "their",
    "there", "these", "this", "those", "to", "use", "was", "were", "when",
    "which", "while", "with", "you", "your",
})


def _load_qdrant_docs() -> list[dict]:
    payload = json.loads((DATA_DIR / "qdrant_docs_real.json").read_text(encoding="utf-8"))
    return payload["docs"]


def _load_scifact() -> dict:
    return json.loads((DATA_DIR / "scifact_sample.json").read_text(encoding="utf-8"))


DOCS = _load_qdrant_docs()


def tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def resolve_qdrant_url(url: str | None) -> str:
    """Resolve Qdrant URL from CLI arg, QDRANT_URL env var, or local default."""
    cleaned = (url or "").strip()
    if cleaned:
        return cleaned
    env_url = os.environ.get("QDRANT_URL", "").strip()
    return env_url or "http://localhost:6333"


def connect_client(url: str | None = None, memory: bool = False) -> QdrantClient:
    """Create a QdrantClient for either in-memory mode or a Qdrant server."""
    if memory:
        return QdrantClient(":memory:")
    return QdrantClient(
        url=resolve_qdrant_url(url),
        api_key=os.environ.get("QDRANT_API_KEY") or None,
    )


def ensure_demo_collections(client: QdrantClient, remote: bool) -> None:
    """Seed workshop collections automatically if missing."""
    if not client.collection_exists("agent_demo") or not client.collection_exists("agent_scifact"):
        print("Seeding real Qdrant docs (agent_demo) & BEIR SciFact (agent_scifact)...")
        seed_collections(client, remote=remote)


def encode_dense(text: str) -> list[float]:
    """Build an L2-normalized 128-dim semantic subword + bigram vector without GPU downloads."""
    vec = np.zeros(DENSE_DIM, dtype=np.float32)
    toks = [t for t in tokenize(text) if t not in _STOPWORDS] or tokenize(text)
    feats = list(toks)
    feats.extend(f"{a}_{b}" for a, b in zip(toks, toks[1:]))
    for tok in toks:
        if len(tok) >= 4:
            feats.extend(tok[i : i + 3] for i in range(len(tok) - 2))
    for feat in feats:
        h = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(h[:4], "little") % DENSE_DIM
        sign = 1.0 if (h[4] & 1) else -1.0
        weight = 2.0 if "_" in feat else (1.5 if len(feat) > 3 else 0.6)
        vec[idx] += sign * weight
    norm = float(np.linalg.norm(vec))
    if norm == 0.0:
        vec[0] = 1.0
        norm = 1.0
    return [round(float(x / norm), 6) for x in vec]


def encode_sparse(text: str) -> dict:
    """Build a deterministic sublinear-TF BM25 sparse vector over 1M hashed token IDs."""
    counts: dict[int, int] = {}
    for tok in tokenize(text):
        h = hashlib.blake2b(tok.encode("utf-8"), digest_size=4).digest()
        tid = int.from_bytes(h, "little") % 1_000_000
        counts[tid] = counts.get(tid, 0) + 1
    items = sorted((tid, round(1.0 + math.log(cnt), 6)) for tid, cnt in counts.items())
    return {"indices": [k for k, _ in items], "values": [v for _, v in items]}


def build_artifacts(out_dir: Path) -> None:
    """Generate QueryRequest examples and 50/50 real BEIR SciFact dev & held-out files."""
    out_dir.mkdir(parents=True, exist_ok=True)
    probe_text = "IDF Modifier inverse document frequency sparse vectors rare items"
    sample_dense = encode_dense(probe_text)
    sample_sparse = encode_sparse(probe_text)

    good_req = models.QueryRequest(
        prefetch=[
            models.Prefetch(
                query=sample_dense,
                using="dense",
                filter=models.Filter(
                    must=[models.FieldCondition(key="tenant_id", match=models.MatchValue(value="t_cloud"))]
                ),
                params=models.SearchParams(acorn=models.AcornSearchParams(enable=True)),
                limit=10,
            ),
            models.Prefetch(
                query=models.SparseVector(**sample_sparse),
                using="bm25",
                filter=models.Filter(
                    must=[models.FieldCondition(key="tenant_id", match=models.MatchValue(value="t_cloud"))]
                ),
                params=models.SearchParams(
                    idf=models.IdfCorpusParams(
                        corpus=models.Filter(
                            must=[models.FieldCondition(key="tenant_id", match=models.MatchValue(value="t_cloud"))]
                        )
                    )
                ),
                limit=10,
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

    scifact = _load_scifact()
    dev_queries = [
        {
            "id": f"dev-{q['id']}",
            "text": q["text"],
            "dense": encode_dense(q["text"]),
            "sparse": encode_sparse(q["text"]),
            "qrels": q["qrels"],
        }
        for q in scifact["dev_queries"]
    ]
    heldout_queries = [
        {
            "id": f"held-{q['id']}",
            "text": q["text"],
            "dense": encode_dense(q["text"]),
            "sparse": encode_sparse(q["text"]),
            "qrels": q["qrels"],
        }
        for q in scifact["heldout_queries"]
    ]
    (out_dir / "dev.json").write_text(json.dumps(dev_queries, indent=2) + "\n")
    (out_dir / "heldout.json").write_text(json.dumps(heldout_queries, indent=2) + "\n")


def _recreate_hybrid_collection(client: QdrantClient, name: str, modifier: models.Modifier) -> None:
    if client.collection_exists(name):
        client.delete_collection(name)
    client.create_collection(
        collection_name=name,
        vectors_config={"dense": models.VectorParams(size=DENSE_DIM, distance=models.Distance.COSINE)},
        sparse_vectors_config={"bm25": models.SparseVectorParams(modifier=modifier)},
    )


def seed_collections(client: QdrantClient, remote: bool) -> None:
    """Seed real Qdrant doc collections (agent_demo, agent_demo_broken) and real BEIR SciFact (agent_scifact)."""
    doc_points = [
        models.PointStruct(
            id=int(doc["id"]),
            vector={"dense": encode_dense(doc["text"]), "bm25": models.SparseVector(**encode_sparse(doc["text"]))},
            payload={
                "tenant_id": doc["tenant_id"],
                "category": doc["category"],
                "title": doc["title"],
                "source_url": doc["source_url"],
                "age_days": int(doc["id"]),
                "text": doc["text"],
            },
        )
        for doc in DOCS
    ]
    for name, modifier in [("agent_demo", models.Modifier.IDF), ("agent_demo_broken", models.Modifier.NONE)]:
        _recreate_hybrid_collection(client, name, modifier)
        if remote and name == "agent_demo":
            client.create_payload_index(
                collection_name=name,
                field_name="tenant_id",
                field_schema=models.KeywordIndexParams(type=models.KeywordIndexType.KEYWORD, is_tenant=True),
            )
            client.create_payload_index(
                collection_name=name,
                field_name="category",
                field_schema=models.PayloadSchemaType.KEYWORD,
            )
        client.upsert(collection_name=name, points=doc_points, wait=True)

    scifact = _load_scifact()
    scifact_points = [
        models.PointStruct(
            id=int(doc["id"]),
            vector={
                "dense": encode_dense(f"{doc['title']} {doc['text']}"),
                "bm25": models.SparseVector(**encode_sparse(f"{doc['title']} {doc['text']}")),
            },
            payload={"title": doc["title"], "text": doc["text"]},
        )
        for doc in scifact["docs"]
    ]
    _recreate_hybrid_collection(client, "agent_scifact", models.Modifier.IDF)
    client.upsert(collection_name="agent_scifact", points=scifact_points, wait=True)
