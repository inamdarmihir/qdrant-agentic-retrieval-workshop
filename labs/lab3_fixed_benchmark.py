"""Lab 3 (Reference Fix): GREEN readiness, cold/warm p50/p99, split discipline, JSONL output."""
import argparse
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
from qdrant_client import QdrantClient, models
from qdrant_workshop import ndcg, oracle_ceiling, preflight_hybrid_search
from qdrant_workshop.fixtures import build_artifacts, connect_client, resolve_qdrant_url, seed_collections


def wait_until_green(client: QdrantClient, collection: str) -> None:
    while True:
        status = getattr(client.get_collection(collection), "status", None)
        if status is None or status == models.CollectionStatus.GREEN:
            return
        time.sleep(0.5)


def measure_pass(client: QdrantClient, collection: str, queries: list[dict], depth: int, mode: str = "hybrid"):
    rows = []
    for q in queries:
        sparse = models.SparseVector(**q["sparse"])
        if mode == "dense":
            req = dict(query=q["dense"], using="dense")
        elif mode == "sparse":
            req = dict(query=sparse, using="bm25")
        else:
            req = dict(
                prefetch=[
                    models.Prefetch(query=q["dense"], using="dense", limit=depth),
                    models.Prefetch(query=sparse, using="bm25", limit=depth),
                ],
                query=models.FusionQuery(fusion=models.Fusion.DBSF),
            )
        t0 = time.perf_counter()
        res = client.query_points(collection_name=collection, limit=5, **req)
        client_ms = (time.perf_counter() - t0) * 1000
        ids = [str(p.id) for p in res.points]
        rows.append({
            "query_id": q["id"],
            "mode": mode,
            "ndcg_at_5": ndcg(ids, q["qrels"], k=5),
            "oracle_ceiling_at_5": oracle_ceiling(ids, q["qrels"], k=5),
            "client_ms": round(client_ms, 3),
            "server_s": getattr(res, "time", None),
            "ids": ids,
        })
    lat = [r["client_ms"] for r in rows]
    srv = [r["server_s"] * 1000 for r in rows if isinstance(r["server_s"], (int, float))]
    return {
        "mean_ndcg": float(np.mean([r["ndcg_at_5"] for r in rows])),
        "mean_oracle_ceiling": float(np.mean([r["oracle_ceiling_at_5"] for r in rows])),
        "p50_ms": float(np.percentile(lat, 50)),
        "p99_ms": float(np.percentile(lat, 99)),
        "server_p50_ms": float(np.percentile(srv, 50)) if srv else None,
        "rows": rows,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--url", default=None, help="Qdrant URL (uses QDRANT_URL if set; otherwise runs in-memory)")
    ap.add_argument("--memory", action="store_true", help="Force Qdrant in-memory mode")
    args = ap.parse_args()

    use_memory = args.memory or (args.url is None and not os.environ.get("QDRANT_URL", "").strip())
    artifacts = Path(__file__).parent / "artifacts"
    if not (artifacts / "dev.json").exists() or not (artifacts / "heldout.json").exists():
        build_artifacts(artifacts)
    dev_q = json.loads((artifacts / "dev.json").read_text())
    held_q = json.loads((artifacts / "heldout.json").read_text())

    client = connect_client(url=args.url, memory=use_memory)
    try:
        seed_collections(client, remote=not use_memory)
        wait_until_green(client, "agent_demo")  # Fix B

        findings = preflight_hybrid_search(client, "agent_demo", "bm25", labeled_query_count=len(dev_q))
        assert not any(f.level == "error" for f in findings)

        # Fix E: tune only on dev.json
        best_depth = max([3, 5, 8], key=lambda d: measure_pass(client, "agent_demo", dev_q, d)["mean_ndcg"])

        # Fix C & D: separate cold pass from warmed pass, report p50, p99, server time, baselines, & oracle ceiling
        cold = measure_pass(client, "agent_demo", held_q, best_depth)
        warm = measure_pass(client, "agent_demo", held_q, best_depth)
        dense_base = measure_pass(client, "agent_demo", held_q, best_depth, mode="dense")
        sparse_base = measure_pass(client, "agent_demo", held_q, best_depth, mode="sparse")

        # Fix F: persist raw per-query rows
        out_dir = ROOT / "results"
        out_dir.mkdir(exist_ok=True)
        out_file = out_dir / "lab3_heldout.jsonl"
        out_file.write_text("\n".join(json.dumps(r) for r in warm["rows"]) + "\n")
        srv_str = f" server_p50={warm['server_p50_ms']:.2f}ms" if warm["server_p50_ms"] is not None else ""
        print(
            f"best_depth={best_depth} cold_p50={cold['p50_ms']:.2f}ms "
            f"warm_p50={warm['p50_ms']:.2f}ms warm_p99={warm['p99_ms']:.2f}ms{srv_str} "
            f"heldout_ndcg={warm['mean_ndcg']:.4f} oracle_ceiling={warm['mean_oracle_ceiling']:.4f} "
            f"(dense={dense_base['mean_ndcg']:.4f}, bm25={sparse_base['mean_ndcg']:.4f})"
        )
        print(f"Saved raw per-query rows to {out_file}")
    except Exception as exc:
        target = ":memory:" if use_memory else resolve_qdrant_url(args.url)
        print(f"Error running Lab 3 against Qdrant at {target}: {exc}")
        print("Ensure Qdrant is running, or omit --url to run in-memory.")
        raise SystemExit(1) from exc
    finally:
        client.close()


if __name__ == "__main__":
    main()
