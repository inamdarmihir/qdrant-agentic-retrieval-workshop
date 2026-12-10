<p align="center">
  <a href="https://github.com/inamdarmihir/qdrant-agentic-retrieval-workshop">
    <img src="docs/assets/banner.svg" width="840px" alt="Agentic Retrieval Engineering with Qdrant — Workshop & Reference Kit">
  </a>
</p>

<p align="center">
  <a href="#60-second-workshop-quickstart">Quickstart</a>
  ·
  <a href="labs/README.md">Hands-On Labs</a>
  ·
  <a href="docs/PREFLIGHT_CHECKS.md">Preflight Reference</a>
  ·
  <a href="docs/AGENTIC_ARCHITECTURE.md">Agentic Architecture</a>
  ·
  <a href="docs/BENCHMARK_DISCIPLINE.md">Benchmark Discipline</a>
  ·
  <a href="docs/MCP_AND_CI_SETUP.md">MCP &amp; CI</a>
  ·
  <a href="AGENTS.md">AGENTS.md</a>
</p>

# Agentic Retrieval Engineering with Qdrant

A standalone, zero-download hands-on workshop and reusable engineering reference for **Agentic Retrieval with Qdrant** (built for **Agentic CloudVerse Kolkata — AAIF × Cloud Native Kolkata**).

| Pillar | What you get |
| --- | --- |
| **Zero-Wi-Fi Workshop (`labs/`)** | Runs in <2 seconds with no GPU, no API keys, and no large model downloads (`Docker`, `Qdrant Cloud Free`, or `:memory:`). |
| **Qdrant Query API (`lab1`)** | Multi-stage `Prefetch` + root `FusionQuery(DBSF)` + `is_tenant=True` multi-tenancy in one round-trip. |
| **Self-Correcting QPP Loop (`lab2`)** | Deterministic Query Performance Prediction (`top_score`, `dense_variance`, `dense_sparse_overlap`) before LLM/reranker spend. |
| **Deterministic Preflight (`qdrant-preflight`)** | Read-only collection & `QueryRequest` audit catching `idf_missing`, `nested_fusion`, `optimiser_not_green`, and `unindexed_filter_field` (`exit 2`). |
| **Documentation Hub (`docs/` + `AGENTS.md`)** | Drop-in `AGENTS.md` contract, MCP setup, GitHub Actions CI gate, and full Qdrant v1.20+ architecture notes. |

---

## 60-Second Workshop Quickstart

Choose **one** Qdrant target:
- **Docker (Qdrant v1.20+):**
  ```bash
  docker run -d --name qdrant-lab -p 6333:6333 qdrant/qdrant:latest
  export QDRANT_URL="http://localhost:6333"
  ```
- **Qdrant Cloud Free Tier (if venue Wi-Fi blocks Docker pulls):** create a 1GB cluster at [`cloud.qdrant.io`](https://cloud.qdrant.io) and export `QDRANT_URL` + `QDRANT_API_KEY`.
- **In-Memory (`:memory:`):** omit Docker and pass `--memory` to any lab script.

Clone, install, and seed `agent_demo` + `agent_demo_broken` in under 2 seconds:

```bash
git clone https://github.com/inamdarmihir/qdrant-agentic-retrieval-workshop.git
cd qdrant-agentic-retrieval-workshop
pip install -e ".[dev]"

python labs/lab0_seed.py --url "${QDRANT_URL:-}"   # or: python labs/lab0_seed.py --memory
```

---

## Walk the Four Labs

| Lab | Command / Artifact | What it teaches |
| --- | --- | --- |
| **Lab 0: Sandbox** | `python labs/lab0_seed.py` | Seeds `agent_demo` (`Modifier.IDF`, `is_tenant=True`) & `agent_demo_broken` + JSON fixtures |
| **Lab 1: Grounding & Query API** | `python labs/lab1_query_api.py` + [`AGENTS.md`](AGENTS.md) | `llms.txt`, Skills, Docs MCP + multi-stage `client.query_points()` |
| **Lab 2: Preflight + QPP Loop** | `qdrant-preflight check ...` + `python labs/lab2_qpp_agent_loop.py` | Catch `idf_missing` (`exit 2`) and self-correct weak retrieval via QPP |
| **Lab 3: Break the Benchmark** | `python labs/lab3_broken_benchmark.py` vs [`lab3_fixed_benchmark.py`](labs/lab3_fixed_benchmark.py) | Spot 6 silent flaws (`# A`–`# F`), then verify cold/warm `p50`/`p99` + JSONL output |

See [`labs/README.md`](labs/README.md) for copy-paste commands for every step.

---

## Documentation Standpoint

| Guide | Purpose |
| --- | --- |
| [`AGENTS.md`](AGENTS.md) | Copy-paste coding-agent specification (`llms.txt`, `Skills`, `Docs MCP`, `query_points()`, `agent_*` safety) |
| [`docs/PREFLIGHT_CHECKS.md`](docs/PREFLIGHT_CHECKS.md) | Every finding `code`, default `level`, Qdrant internals, and exact fix |
| [`docs/AGENTIC_ARCHITECTURE.md`](docs/AGENTIC_ARCHITECTURE.md) | Query API, QPP gating, shard fan-out, oracle reranker ceiling, Qdrant `v1.20` (`turbo8`, `is_tenant=True`) |
| [`docs/BENCHMARK_DISCIPLINE.md`](docs/BENCHMARK_DISCIPLINE.md) | Avoiding synthetic data, closed-client omission, cold/warm mixing, and dev/held-out leakage |
| [`docs/MCP_AND_CI_SETUP.md`](docs/MCP_AND_CI_SETUP.md) | Zero-auth Qdrant Docs MCP + GitHub Actions preflight workflow |

---

## CLI Quick Reference (`qdrant-preflight`)

```bash
# 1. Read-only preflight check (exits 2 on errors; add --strict to fail on warnings too)
qdrant-preflight check \
  --url http://localhost:6333 \
  --collection agent_demo \
  --sparse-name bm25 \
  --request labs/artifacts/my-request.json \
  --output results/check.json

# 2. Read-only fusion sweep (dense & sparse baselines + DBSF/RRF + oracle ceiling + 95% bootstrap CI)
qdrant-preflight sweep \
  --url http://localhost:6333 \
  --collection agent_demo \
  --queries labs/artifacts/dev.json \
  --depths 5 10 --limit 5 \
  --output results/sweep.json
```

---

## Repository Layout

| Path | Purpose |
| --- | --- |
| `AGENTS.md` | Reusable coding-agent contract for Qdrant retrieval engineering |
| `qdrant_workshop/preflight.py` | Read-only collection health, IDF, filter index, and `QueryRequest` AST checks |
| `qdrant_workshop/qpp.py` | Deterministic Query Performance Prediction signals (`compute_qpp_signals`) |
| `qdrant_workshop/evals.py` | `ndcg`, `oracle_ceiling`, `paired_interval`, `run_sweep`, and query validation |
| `qdrant_workshop/cli.py` | `qdrant-preflight check` / `sweep` CLI (`--strict`, `exit 2`) |
| `labs/` | Zero-download hands-on labs (`lab0`–`lab3`) and generated JSON artifacts |
| `docs/` | Reference docs for preflight codes, agentic architecture, benchmarks, MCP, and CI |
| `tests/test_workshop.py` | Offline unit & integration tests (`pytest -q`) |

---

## Companion Benchmark & License

- Full BEIR SciFact (5,183 abstracts, FastEmbed MiniLM + `Qdrant/bm25`) reproduction lives in the companion benchmark repo: [`inamdarmihir/qdrant-hybrid-preflight`](https://github.com/inamdarmihir/qdrant-hybrid-preflight).
- Official Qdrant references: [Documentation](https://qdrant.tech/documentation/) · [Frameworks](https://qdrant.tech/documentation/frameworks/) · [Agentic Benchmarking](https://qdrant.tech/blog/agentic-benchmarking/) · [Qdrant 1.20 Performance](https://qdrant.tech/blog/qdrant-1.20-performance/).
- License: [MIT](LICENSE).
