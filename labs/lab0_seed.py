"""Lab 0: Seed agent_demo, agent_demo_broken, and JSON artifacts in labs/artifacts/."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from qdrant_workshop.fixtures import build_artifacts, connect_client, resolve_qdrant_url, seed_collections


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--url", default=None, help="Qdrant URL (defaults to QDRANT_URL or http://localhost:6333)")
    ap.add_argument("--memory", action="store_true", help="Use Qdrant in-memory mode instead of a server")
    args = ap.parse_args()

    artifacts = Path(__file__).parent / "artifacts"
    build_artifacts(artifacts)
    print(f"Wrote lab artifacts to {artifacts}")

    client = connect_client(url=args.url, memory=args.memory)
    try:
        seed_collections(client, remote=not args.memory)
        print("Seeded collections: agent_demo (healthy) and agent_demo_broken (missing Modifier.IDF)")
    except Exception as exc:
        target = ":memory:" if args.memory else resolve_qdrant_url(args.url)
        print(f"Error connecting to Qdrant at {target}: {exc}")
        print("Start Docker (`docker run -d --name qdrant-lab -p 6333:6333 qdrant/qdrant:latest`), set QDRANT_URL/QDRANT_API_KEY, or pass --memory.")
        raise SystemExit(1) from exc
    finally:
        client.close()


if __name__ == "__main__":
    main()
