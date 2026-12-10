"""Lab 3 (Reference Fix): GREEN readiness, cold/warm p50/p99, split discipline, JSONL output."""
import argparse
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
from qdrant_client import QdrantClient, models
from qdrant_workshop import ndcg, preflight_hybrid_search
from qdrant_workshop.fixtures import build_artifacts, connect_client, resolve_qdrant_url, seed_collections


def wait_until_green(client: QdrantClient, collection: str) -> None:
    while True:
        status = getattr(client.get_collection(collection), "status", None)
        if status is None or status == models.CollectionStatus.GREEN:
            return
        time.sleep(0.5)


def measure_pass(client: QdrantClient, collection: str, queries: list[dict], depth: int):
    rows = []
    for q in queries:
        t0 = time.perf_counter()
        res = client.query_points(
            collection_name=collection,
            prefetch=[
                models.Prefetch(query=q["dense"], using="dense", limit=depth),
                models.Prefetch(query=models.SparseVector(**q["sparse"]), using="bm25", limit=depth),
            ],
            query=models.FusionQuery(fusion=models.Fusion.DBSF),
            limit=5,
        )
        client_ms = (time.perf_counter() - t0) * 1000
        ids = [str(p.id) for p in res.points]
        rows.append({
            "query_id": q["id"],
            "ndcg_at_5": ndcg(ids, q["qrels"], k=5),
            "client_ms": round(client_ms, 3),
            "server_s": getattr(res, "time", None),
            "ids": ids,
        })
    lat = [r["client_ms"] for r in rows]
    return {
        "mean_ndcg": float(np.mean([r["ndcg_at_5"] for r in rows])),
        "p50_ms": float(np.percentile(lat, 50)),
        "p99_ms": float(np.percentile(lat, 99)),
        "rows": rows,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--url", default=None, help="Qdrant URL (if omitted, runs in-memory)")
    ap.add_argument("--memory", action="store_true", help="Force Qdrant in-memory mode (default when --url is unset)")
    args = ap.parse_args()

    use_memory = args.memory or args.url is None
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

        # Fix C & D: separate cold pass from warmed pass, report p50 and p99
        cold = measure_pass(client, "agent_demo", held_q, best_depth)
        warm = measure_pass(client, "agent_demo", held_q, best_depth)

        # Fix F: persist raw per-query rows
        out_dir = ROOT / "results"
        out_dir.mkdir(exist_ok=True)
        out_file = out_dir / "lab3_heldout.jsonl"
        out_file.write_text("\n".join(json.dumps(r) for r in warm["rows"]) + "\n")
        print(
            f"best_depth={best_depth} cold_p50={cold['p50_ms']:.2f}ms "
            f"warm_p50={warm['p50_ms']:.2f}ms warm_p99={warm['p99_ms']:.2f}ms heldout_ndcg={warm['mean_ndcg']:.4f}"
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
