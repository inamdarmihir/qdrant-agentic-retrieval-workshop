"""Read-only Qdrant retrieval preflight & fusion sweep CLI (`qdrant-preflight`)."""
import argparse
import json
import os
from pathlib import Path
import sys
from qdrant_client import QdrantClient, models
from . import __version__
from .evals import run_sweep
from .fixtures import resolve_qdrant_url, seed_collections
from .preflight import preflight_hybrid_search


def main(argv=None):
    p = argparse.ArgumentParser(prog="qdrant-preflight", description=__doc__)
    p.add_argument("command", choices=["check", "sweep"])
    p.add_argument("--url", default=None, help="Qdrant URL (defaults to QDRANT_URL or http://localhost:6333)")
    p.add_argument(
        "--memory",
        action="store_true",
        help="Seed and inspect workshop demo collections in-memory (offline fallback; production audits use --url)",
    )
    p.add_argument("--collection", required=True)
    p.add_argument("--sparse-name", default="bm25")
    p.add_argument("--dense-name", default="dense")
    p.add_argument("--encoder-includes-idf", action="store_true")
    p.add_argument("--bm25-avg-len", type=float)
    p.add_argument("--measured-avg-len", type=float)
    p.add_argument("--labeled-query-count", type=int)
    p.add_argument("--request", help="JSON QueryRequest matching your production query")
    p.add_argument("--queries", help="JSON list with id, dense, sparse, qrels")
    p.add_argument("--depths", type=int, nargs="+", default=[5, 10])
    p.add_argument("--ks", type=int, nargs="+", default=[2, 20, 61])
    p.add_argument("--limit", type=int, default=5)
    p.add_argument(
        "--strict",
        action="store_true",
        help="Treat warning findings (e.g. nested_fusion, unindexed_filter_field) as exit code 2",
    )
    p.add_argument("--output", default=None, help="Optional JSON report path (prints to stdout if omitted)")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = p.parse_args(argv)

    url = ":memory:" if args.memory else resolve_qdrant_url(args.url)
    try:
        request = models.QueryRequest.model_validate_json(Path(args.request).read_text()) if args.request else None
        queries = json.loads(Path(args.queries).read_text()) if args.queries else None
    except (OSError, ValueError) as exc:
        print(f"Error reading input file: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc

    client = (
        QdrantClient(":memory:")
        if args.memory
        else QdrantClient(url=url, api_key=os.environ.get("QDRANT_API_KEY") or None)
    )
    try:
        if args.memory:
            seed_collections(client, remote=False)
        findings = preflight_hybrid_search(
            client,
            args.collection,
            args.sparse_name,
            query_request=request,
            bm25_avg_len=args.bm25_avg_len,
            measured_avg_len=args.measured_avg_len,
            labeled_query_count=len(queries) if queries is not None else args.labeled_query_count,
            expects_idf=not args.encoder_includes_idf,
        )
        report = {"preflight": [x.to_dict() for x in findings]}
        if args.command == "sweep":
            if queries is None:
                p.error("sweep requires --queries")
            if any(x.level == "error" for x in findings):
                p.error("preflight errors must be fixed before sweep")
            report["sweep"] = run_sweep(
                client,
                args.collection,
                queries,
                args.dense_name,
                args.sparse_name,
                args.depths,
                args.ks,
                limit=args.limit,
            )
        if args.output:
            out_path = Path(args.output)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(report, indent=2) + "\n")
    except SystemExit:
        raise
    except Exception as exc:
        print(f"Error running qdrant-preflight against {url} (collection={args.collection!r}): {exc}", file=sys.stderr)
        print("Ensure Qdrant is reachable (Docker or Qdrant Cloud), QDRANT_API_KEY is set if needed, and the collection exists.", file=sys.stderr)
        raise SystemExit(1) from exc
    finally:
        client.close()

    print(json.dumps(report["preflight"], indent=2))
    fail_levels = {"error", "warning"} if args.strict else {"error"}
    if any(x.level in fail_levels for x in findings):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
