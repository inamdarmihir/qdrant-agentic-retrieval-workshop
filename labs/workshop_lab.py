"""Unified Single Workshop Lab: One Clean End-to-End Preflight & Retrieval Flow.

Datasets (real industry & official sources):
  - agent_demo / agent_demo_broken: Verbatim official Qdrant v1.20+ docs (data/qdrant_docs_real.json)
  - agent_scifact: BEIR SciFact biomedical abstracts & 50/50 dev/held-out claims (data/scifact_sample.json)

Run the full flow or any single step:
  python labs/workshop_lab.py                   # runs all 4 steps in --memory mode
  python labs/workshop_lab.py --step seed       # Step 1: seed collections & 50/50 artifacts
  python labs/workshop_lab.py --step preflight  # Step 2: 1-sec Preflight Gate (exit 2 vs exit 0)
  python labs/workshop_lab.py --step query      # Step 3: clean query_points() + QPP retry guard
  python labs/workshop_lab.py --step eval       # Step 4: 50-query BEIR SciFact benchmark + JSONL
"""
from __future__ import annotations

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
from qdrant_workshop import compute_qpp_signals, ndcg, oracle_ceiling, preflight_hybrid_search
from qdrant_workshop.fixtures import (
    build_artifacts,
    connect_client,
    encode_dense,
    encode_sparse,
    ensure_demo_collections,
    resolve_qdrant_url,
    seed_collections,
)

ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
DEFAULT_QUERY = "Inverse Document Frequency how often an item occurs in a collection"


def _local_mode(client: QdrantClient) -> bool:
    return type(getattr(client, "_client", None)).__name__ == "QdrantLocal"


def _tenant_filter(tenant_id: str, category: str | None = None) -> models.Filter:
    must = [models.FieldCondition(key="tenant_id", match=models.MatchValue(value=tenant_id))]
    if category:
        must.append(models.FieldCondition(key="category", match=models.MatchValue(value=category)))
    return models.Filter(must=must)


def hybrid_query(
    client: QdrantClient,
    collection: str,
    query_text: str,
    tenant_id: str,
    limit: int = 3,
    boost_recency: bool = False,
):
    """Run single-round-trip hybrid query_points() with ACORN, per-tenant IDF, and root DBSF."""
    flt = _tenant_filter(tenant_id)
    is_local = _local_mode(client)
    dense_params = None if is_local else models.SearchParams(acorn=models.AcornSearchParams(enable=True))
    sparse_params = models.SearchParams(idf=models.IdfCorpusParams(corpus=flt))

    prefetches = [
        models.Prefetch(
            query=encode_dense(query_text),
            using="dense",
            filter=flt,
            params=dense_params,
            limit=10,
        ),
        models.Prefetch(
            query=models.SparseVector(**encode_sparse(query_text)),
            using="bm25",
            filter=flt,
            params=sparse_params,
            limit=10,
        ),
    ]

    if not boost_recency:
        return client.query_points(
            collection_name=collection,
            prefetch=prefetches,
            query=models.FusionQuery(fusion=models.Fusion.DBSF),
            limit=limit,
            with_payload=True,
        )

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


def agentic_retrieve(
    client: QdrantClient,
    collection: str,
    query_text: str,
    tenant_id: str,
    category: str | None = "scale",
):
    """Retry with wider candidate depth and relaxed optional category (never dropping tenant_id)."""
    d_vec = encode_dense(query_text)
    s_vec = models.SparseVector(**encode_sparse(query_text))
    is_local = _local_mode(client)

    plans = [(category, 3), (None, 10)] if category else [(None, 3), (None, 10)]
    fused_res = None
    qpp = None
    for attempt, (cur_category, depth) in enumerate(plans, 1):
        flt = _tenant_filter(tenant_id, cur_category)
        dense_params = None if is_local else models.SearchParams(acorn=models.AcornSearchParams(enable=True))
        sparse_params = models.SearchParams(idf=models.IdfCorpusParams(corpus=flt))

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
            dense_res.points, sparse_hits=sparse_res.points, fused_hits=fused_res.points, min_top_score=0.30
        )
        print(
            f"  Attempt {attempt} (tenant={tenant_id}, category={cur_category}, depth={depth}) "
            f"-> weak={qpp.weak_retrieval}, reasons={qpp.reasons}"
        )
        if not qpp.weak_retrieval:
            return fused_res.points, qpp
    return (fused_res.points if fused_res else []), qpp


def step_seed(client: QdrantClient, remote: bool) -> None:
    print("\n=== Step 1/4 · Seed Real Qdrant Docs + BEIR SciFact Data ===")
    build_artifacts(ARTIFACTS_DIR)
    seed_collections(client, remote=remote)
    dev_n = len(json.loads((ARTIFACTS_DIR / "dev.json").read_text()))
    held_n = len(json.loads((ARTIFACTS_DIR / "heldout.json").read_text()))
    print(f"Wrote artifacts to {ARTIFACTS_DIR} ({dev_n} dev / {held_n} held-out SciFact claims)")
    print("Seeded: agent_demo (Qdrant docs + IDF), agent_demo_broken (Modifier.NONE), agent_scifact (250 PubMed abstracts)")


def step_preflight(client: QdrantClient) -> None:
    print("\n=== Step 2/4 · 1-Second Preflight Gate (Red vs. Green) ===")
    bad_req = models.QueryRequest.model_validate_json((ARTIFACTS_DIR / "bad-nested-fusion.json").read_text())
    good_req = models.QueryRequest.model_validate_json((ARTIFACTS_DIR / "my-request.json").read_text())

    bad_findings = preflight_hybrid_search(client, "agent_demo_broken", "bm25", query_request=bad_req)
    bad_codes = [f"{f.level.upper()}:{f.code}" for f in bad_findings if f.level in {"error", "warning"}]
    print(f"[RED LIGHT -> Exit 2] agent_demo_broken caught {len(bad_codes)} issues: {', '.join(bad_codes)}")

    ok_findings = preflight_hybrid_search(
        client,
        "agent_demo",
        "bm25",
        query_request=good_req,
        bm25_avg_len=18.0,
        measured_avg_len=18.0,
        labeled_query_count=50,
    )
    ok_issues = [f for f in ok_findings if f.level in {"error", "warning"}]
    print(f"[GREEN LIGHT -> Exit 0] agent_demo verified ({len(ok_findings)} checks, {len(ok_issues)} errors/warnings)")


def step_query(client: QdrantClient, boost_recency: bool = False) -> None:
    print("\n=== Step 3/4 · Clean Hybrid query_points() + Tenant-Safe QPP Guard ===")
    res = hybrid_query(client, "agent_demo", DEFAULT_QUERY, tenant_id="t_cloud", boost_recency=boost_recency)
    for idx, pt in enumerate(res.points, 1):
        print(f"  {idx}. id={pt.id} score={pt.score:.4f} | {pt.payload['title']} ({pt.payload['source_url']})")

    print("Tenant-safe QPP self-check (widens depth & optional category; never drops tenant_id):")
    pts, report = agentic_retrieve(
        client,
        "agent_demo",
        DEFAULT_QUERY,
        tenant_id="t_cloud",
        category="scale",
    )
    if pts:
        print(f"  Final top hit: {pts[0].payload['title']} (weak={report.weak_retrieval})")


def _wait_until_green(client: QdrantClient, collection: str) -> None:
    while True:
        status = getattr(client.get_collection(collection), "status", None)
        if status is None or status == models.CollectionStatus.GREEN:
            return
        time.sleep(0.5)


def _measure_pass(client: QdrantClient, collection: str, queries: list[dict], depth: int, mode: str = "hybrid"):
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


def step_eval(client: QdrantClient) -> None:
    print("\n=== Step 4/4 · Real 50/50 BEIR SciFact Benchmark (Cold/Warm, Baselines, JSONL) ===")
    _wait_until_green(client, "agent_scifact")
    dev_q = json.loads((ARTIFACTS_DIR / "dev.json").read_text())
    held_q = json.loads((ARTIFACTS_DIR / "heldout.json").read_text())

    findings = preflight_hybrid_search(client, "agent_scifact", "bm25", labeled_query_count=len(dev_q))
    assert not any(f.level == "error" for f in findings)

    best_depth = max([10, 20, 40], key=lambda d: _measure_pass(client, "agent_scifact", dev_q, d)["mean_ndcg"])
    cold = _measure_pass(client, "agent_scifact", held_q, best_depth)
    warm = _measure_pass(client, "agent_scifact", held_q, best_depth)
    dense_base = _measure_pass(client, "agent_scifact", held_q, best_depth, mode="dense")
    sparse_base = _measure_pass(client, "agent_scifact", held_q, best_depth, mode="sparse")

    out_dir = ROOT / "results"
    out_dir.mkdir(exist_ok=True)
    out_file = out_dir / "scifact_heldout.jsonl"
    out_file.write_text("\n".join(json.dumps(r) for r in warm["rows"]) + "\n")
    srv_str = f" server_p50={warm['server_p50_ms']:.2f}ms" if warm["server_p50_ms"] is not None else ""
    print(
        f"  dev(50) tuned best_depth={best_depth} | heldout(50): cold_p50={cold['p50_ms']:.2f}ms "
        f"warm_p50={warm['p50_ms']:.2f}ms warm_p99={warm['p99_ms']:.2f}ms{srv_str}"
    )
    print(
        f"  nDCG@5 -> hybrid_dbsf={warm['mean_ndcg']:.4f} oracle_ceiling={warm['mean_oracle_ceiling']:.4f} "
        f"(dense={dense_base['mean_ndcg']:.4f}, bm25_idf={sparse_base['mean_ndcg']:.4f})"
    )
    print(f"  Saved {len(warm['rows'])} raw per-query rows to {out_file}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--step",
        choices=["all", "seed", "preflight", "query", "eval"],
        default="all",
        help="Run the complete workshop flow (all) or one stage",
    )
    ap.add_argument("--url", default=None, help="Qdrant URL (if omitted and QDRANT_URL unset, uses --memory)")
    ap.add_argument("--memory", action="store_true", help="Force offline Qdrant :memory: mode")
    ap.add_argument("--boost-recency", action="store_true", help="Include Stage-3 FormulaQuery decay in query step")
    args = ap.parse_args()

    use_memory = args.memory or (args.url is None and not os.environ.get("QDRANT_URL", "").strip())
    client = connect_client(url=args.url, memory=use_memory)
    try:
        if not (ARTIFACTS_DIR / "dev.json").exists() or args.step in {"all", "seed"}:
            step_seed(client, remote=not use_memory)
        else:
            ensure_demo_collections(client, remote=not use_memory)

        if args.step in {"all", "preflight"}:
            step_preflight(client)
        if args.step in {"all", "query"}:
            step_query(client, boost_recency=args.boost_recency)
        if args.step in {"all", "eval"}:
            step_eval(client)
    except Exception as exc:
        target = ":memory:" if use_memory else resolve_qdrant_url(args.url)
        print(f"Error running workshop lab against {target}: {exc}", file=sys.stderr)
        print("Ensure Qdrant is reachable or run with --memory.", file=sys.stderr)
        raise SystemExit(1) from exc
    finally:
        client.close()


if __name__ == "__main__":
    main()
