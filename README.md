<p align="center">
  <a href="https://github.com/inamdarmihir/qdrant-agentic-retrieval-workshop">
    <img src="docs/assets/banner.svg" width="840" alt="Before Your Coding Agent Tunes Retrieval, Run a Preflight">
  </a>
</p>

<p align="center">
  <a href="https://github.com/inamdarmihir/qdrant-agentic-retrieval-workshop/actions/workflows/ci.yml">
    <img src="https://img.shields.io/github/actions/workflow/status/inamdarmihir/qdrant-agentic-retrieval-workshop/ci.yml?branch=main&label=CI&color=6047FF&style=flat-square" alt="CI">
  </a>
  <img src="https://img.shields.io/badge/Qdrant-v1.20%2B-DC244C?style=flat-square" alt="Qdrant v1.20+">
  <img src="https://img.shields.io/badge/Python-3.10%2B-0B0F19?style=flat-square" alt="Python 3.10+">
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/License-MIT-DC244C?style=flat-square" alt="License: MIT">
  </a>
</p>

<p align="center">
  <a href="#why-this-repo">Why This Repo</a>
  ·
  <a href="#setup-60-seconds-zero-docker">Setup</a>
  ·
  <a href="#using-this-repo-in-your-coding-ide">IDE & Agent Guide</a>
  ·
  <a href="#hands-on-labs">Labs</a>
  ·
  <a href="#running-qdrant-preflight-on-your-own-collection">Preflight CLI & Python SDK</a>
  ·
  <a href="#documentation">Documentation</a>
</p>

---

# Before Your Coding Agent Tunes Retrieval, Run a Preflight

Hands-on companion repository for **Agentic CloudVerse, Kolkata** showing how developers and AI coding agents avoid tuning broken search by pairing **Agent Skills** ([`agentskills.io`](https://agentskills.io/), [`github.com/qdrant/skills`](https://github.com/qdrant/skills), [Uber Engineering](https://www.uber.com/us/en/blog/optimizing-ubers-agent-skills/), [Anthropic Skills](https://github.com/anthropics/skills)) with a **1-second read-only preflight gate** (`qdrant-preflight`).

Every lab runs locally in `--memory` mode with `qdrant-client` and `numpy`—no Docker, no GPU, and no LLM API keys required.

---

## Why This Repo

Retrieval bugs rarely throw HTTP 500s—they quietly return 10 plausible wrong chunks. When asked to *"tune search"*, coding agents jump straight to tweaking `limit`, `ef`, or rerankers on top of silent bugs: deprecated `client.search()`, missing `Modifier.IDF` on sparse BM25 vectors, or nested `FusionQuery` inside `Prefetch`.

**Never tune a broken search setup. Run a 2-step Preflight first:**

1. **Agent Skills (`qdrant-advisor` + `.agents/skills/` + `.claude/skills/`)** — Step-by-step skill loading (`npx skills add qdrant/skills/meta/qdrant-advisor`) tells coding agents *"when & why"* before they write a line of code.
2. **Preflight Gate (`qdrant-preflight`)** — 1-second read-only traffic-light check (**Red light `exit 2`** = stop & fix setup first · **Green light `exit 0`** = safe to tune) before anyone wastes time tweaking knobs ([`qdrant_workshop/preflight.py`](qdrant_workshop/preflight.py), [`.github/workflows/preflight-gate.yml`](.github/workflows/preflight-gate.yml)).
3. **Clean Hybrid Query (`lab1_query_api.py`)** — Once the Preflight Gate is green, `client.query_points()` + `Prefetch` + `Modifier.IDF` + root `FusionQuery(DBSF)` puts exact keywords back at Rank `#1` ([`labs/lab1_query_api.py`](labs/lab1_query_api.py)).
4. **Build & Test Your Own `SKILL.md`** — Ready-to-edit 3-step skill templates under [`.agents/skills/`](.agents/skills/my-qdrant-search-check/SKILL.md) (Codex, Cursor, Copilot, Gemini CLI, Antigravity) and [`.claude/skills/`](.claude/skills/my-qdrant-search-check/SKILL.md) (Claude Code) + 4-minute build & 3-minute Skill OFF-vs.-ON check ([`labs/SKILL_EXERCISE.md`](labs/SKILL_EXERCISE.md)), plus deeper QPP & benchmark labs (`lab2`, `lab3`).

### 45-Minute Workshop Walkthrough

| Step | Focus | Entry Point | What You Leave With |
| --- | --- | --- | --- |
| **Setup (1 min)** | Seed healthy vs. broken collections | [`labs/lab0_seed.py`](labs/lab0_seed.py) | `agent_demo` (`Modifier.IDF`) vs. `agent_demo_broken` (`Modifier.NONE`) |
| **Lab 1 (Skills)** | Teach your agent the rules first | `npx skills add qdrant/skills/meta/qdrant-advisor` | Live Qdrant advice + multi-IDE repo rules |
| **Lab 2 (Gate)** | 1-sec Preflight Gate (`exit 2` vs `0`) | `python -m qdrant_workshop.cli check --memory ...` | Automatic Red/Green check before tuning search |
| **Lab 3 (Query)** | Clean query once Preflight is green | [`labs/lab1_query_api.py`](labs/lab1_query_api.py) | Working `query_points()` search (`Modifier.IDF` at `#1`) |
| **Exercise (Build)** | Write & check your own skill | [`.agents/skills/my-qdrant-search-check/SKILL.md`](.agents/skills/my-qdrant-search-check/SKILL.md) · [`.claude/skills/my-qdrant-search-check/SKILL.md`](.claude/skills/my-qdrant-search-check/SKILL.md) | Reusable `SKILL.md` tested OFF vs. ON ([`labs/SKILL_EXERCISE.md`](labs/SKILL_EXERCISE.md)) |
| **Bonus Deep Dives** | Retry loop & benchmark check | [`labs/lab2_qpp_agent_loop.py`](labs/lab2_qpp_agent_loop.py) · [`labs/lab3_fixed_benchmark.py`](labs/lab3_fixed_benchmark.py) | Auto-retry quality loop + `# A`–`# F` benchmark checklist |

---

## Setup (60 Seconds, Zero Docker)

> Everything runs **100% offline in `--memory` mode** out of the box—no Docker, GPU, or API keys needed.

### 1. Clone, Install, and Verify Offline

**macOS / Linux:**
```bash
git clone https://github.com/inamdarmihir/qdrant-agentic-retrieval-workshop.git
cd qdrant-agentic-retrieval-workshop
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q && python labs/lab0_seed.py --memory
```

**Windows (PowerShell):**
```powershell
git clone https://github.com/inamdarmihir/qdrant-agentic-retrieval-workshop.git
cd qdrant-agentic-retrieval-workshop
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest -q; python labs\lab0_seed.py --memory
```

*(Using [`uv`](https://docs.astral.sh/uv/)? Run `uv venv && uv pip install -e ".[dev]"` or `uv run --extra dev pytest -q`.)*

Want to replay all live demos from the talk in one shot?
```bash
python labs/demo_walkthrough.py
```

<details open>
<summary><strong>Live Demo Runbook (Exact Stage Commands in Order — Click to Collapse)</strong></summary>

Activate the prebuilt virtual environment once before starting:
```bash
source .venv/bin/activate
```

1. **Setup check (Slide 14):**
   ```bash
   python labs/lab0_seed.py --memory && pytest -q
   ```
2. **Demo 1 — Skill Rules First (Slide 15):**
   ```bash
   curl -s "https://skills.qdrant.tech/search?query=hybrid+idf" | head -n 20
   cat .agents/skills/my-qdrant-search-check/SKILL.md
   ```
3. **Demo 2 — 1-Second Preflight Gate (`exit 2` vs. `exit 0`, Slide 16):**
   ```bash
   # Red light -> exit 2 (stop before tuning!)
   python -m qdrant_workshop.cli check --memory --collection agent_demo_broken --request labs/artifacts/bad-nested-fusion.json --strict; echo "exit=$?"

   # Green light -> exit 0 (safe to tune!)
   python -m qdrant_workshop.cli check --memory --collection agent_demo --request labs/artifacts/my-request.json; echo "exit=$?"
   ```
4. **Demo 3 — Clean Query After Preflight Passes (Slide 17):**
   ```bash
   python labs/lab1_query_api.py --memory
   ```
5. **Exercise — Starter Skill Check Script (Slide 18):**
   ```bash
   python .agents/skills/my-qdrant-search-check/scripts/verify_search.py
   ```

</details>

Expected output from `lab0_seed.py --memory`:

```text
Wrote lab artifacts to .../labs/artifacts
Seeded collections: agent_demo (healthy) and agent_demo_broken (missing Modifier.IDF)
```

This creates:
- `agent_demo` — `dense` (8-dim cosine) + `bm25` (`Modifier.IDF`) + `tenant_id` keyword payload index (`is_tenant=True`).
- `agent_demo_broken` — identical points, but `bm25` has `Modifier.NONE` so you can observe silent sparse failures and trigger preflight exit code `2`.
- `labs/artifacts/` — `my-request.json`, `bad-nested-fusion.json`, `dev.json`, and `heldout.json`.

### 2. Optional: Connect Docker or Qdrant Cloud

Skip this if you are running with `--memory`. To point the labs or `qdrant-preflight` at a real Qdrant `v1.20+` instance:

```bash
# Option A: Local Docker (Qdrant v1.20+)
docker run -d --name qdrant-lab -p 6333:6333 qdrant/qdrant:latest
export QDRANT_URL="http://localhost:6333"
python labs/lab0_seed.py

# Option B: Qdrant Cloud Free Tier (1 GB cluster at https://cloud.qdrant.io)
# export QDRANT_URL="https://<your-cluster>.cloud.qdrant.io:6333"
# export QDRANT_API_KEY="<your-api-key>"
```

> **Quick note:** If `qdrant-preflight` isn't on `PATH` (for example without `.venv` activated), run `python -m qdrant_workshop.cli ...`.

---

## Hands-On Labs

### Lab 1 — Ground Your Coding Agent & Run `query_points()`

1. Install Qdrant's live Advisor skill (`skills.qdrant.tech`, optional, requires Node.js) or query Qdrant's entry points before letting an agent write Qdrant code:
   ```bash
   npx skills add qdrant/skills/meta/qdrant-advisor
   curl -s https://qdrant.tech/llms.txt | head -n 25
   curl "https://search.qdrant.tech/md/documentation?q=prefetch+fusion+query_points"
   ```
2. Open the repo in Claude Code, Cursor, VS Code, Codex, or Antigravity—[`AGENTS.md`](AGENTS.md) enforces API and evaluation rules, and the bundled MCP configs ([`.mcp.json`](.mcp.json), [`.cursor/mcp.json`](.cursor/mcp.json), [`.vscode/mcp.json`](.vscode/mcp.json), [`.codex/config.toml`](.codex/config.toml)) wire `qdrant-docs` (`https://search.qdrant.tech/mcp`) and `qdrant-cloud` (`https://api.cloud.qdrant.io/mcp`).
3. Run the multi-stage `Prefetch` (ACORN + per-tenant `IdfCorpusParams`) + root `FusionQuery(DBSF)` example (pass `--boost-recency` to include a Stage-3 `FormulaQuery` exponential decay):
   ```bash
   python labs/lab1_query_api.py --memory                  # 2-stage hybrid
   python labs/lab1_query_api.py --memory --boost-recency  # 3-stage with FormulaQuery
   ```
   Expected output:
   ```text
   1. id=2 score=1.1833 | Set Modifier.IDF on sparse BM25 vectors so rare domain terms keep strong weight.
   2. id=1 score=1.1818 | Qdrant Query API uses Prefetch and root FusionQuery DBSF for global hybrid ranking.
   3. id=5 score=0.3832 | Use is_tenant=True payload indexes to partition multi-agent collections on Kubernetes.
   ```

### Lab 2 — Preflight Gate (`exit 2` vs. `exit 0`) & QPP Retrieval Loop

1. Run `qdrant-preflight check` offline with `--memory` first against the broken setup (`exit 2`) and the healthy setup (`exit 0`):
   ```bash
   # Broken setup (missing Modifier.IDF + nested fusion) -> exit 2 (stop before tuning!)
   python -m qdrant_workshop.cli check --memory \
     --collection agent_demo_broken \
     --request labs/artifacts/bad-nested-fusion.json \
     --strict

   # Healthy setup -> exit 0 (ready to tune!)
   python -m qdrant_workshop.cli check --memory \
     --collection agent_demo \
     --request labs/artifacts/my-request.json
   ```
   Or target a running Qdrant server (`$QDRANT_URL` / `http://localhost:6333`) and save full JSON reports to `results/`:
   ```bash
   qdrant-preflight check \
     --collection agent_demo \
     --sparse-name bm25 \
     --request labs/artifacts/my-request.json \
     --bm25-avg-len 18.0 --measured-avg-len 18.0 \
     --labeled-query-count 50 \
     --output results/check_ok.json

   qdrant-preflight check \
     --collection agent_demo_broken \
     --sparse-name bm25 \
     --request labs/artifacts/bad-nested-fusion.json \
     --strict \
     --output results/check_fail.json
   ```
   Expected exit codes: `0` on `agent_demo`, `2` on `agent_demo_broken` (`echo $?` in bash / `$LASTEXITCODE` in PowerShell).
2. Run the deterministic QPP loop (`top_score`, `dense_variance`, `dense_sparse_overlap`):
   ```bash
   python labs/lab2_qpp_agent_loop.py --memory
   ```
   Expected output:
   ```text
   Attempt 1 (tenant=t_cloud, category=scale, depth=3) -> weak=True, reasons=('low_top_score(0.072<0.550)', 'empty_sparse_hits')
   Attempt 2 (tenant=t_cloud, category=None, depth=10) -> weak=False, reasons=()
   Final top hit: Set Modifier.IDF on sparse BM25 vectors so rare domain terms keep strong weight.
   ```

### Lab 3 — Audit a Broken Benchmark

1. Run the deliberately flawed script and identify all six issues (`# A` through `# F`) in [`labs/lab3_broken_benchmark.py`](labs/lab3_broken_benchmark.py):
   ```bash
   python labs/lab3_broken_benchmark.py
   ```
2. Compare against the fixed version in [`labs/lab3_fixed_benchmark.py`](labs/lab3_fixed_benchmark.py):
   ```bash
   python labs/lab3_fixed_benchmark.py
   ```
   This waits for `CollectionStatus.GREEN`, separates cold and warm latency passes (`p50`/`p99` + server time), tunes on `dev.json` only, scores `heldout.json` once beside dense-only and BM25-only baselines + `oracle_ceiling`, and writes raw per-query rows to `results/lab3_heldout.jsonl`.

---

## Running `qdrant-preflight` on Your Own Collection

`check` and `sweep` never write to or modify your collection. If `--url` is omitted, `qdrant-preflight` uses `$QDRANT_URL` or defaults to `http://localhost:6333`.

Export any `models.QueryRequest` from your app to JSON (`Path("query_request.json").write_text(req.model_dump_json(indent=2))`), then run:

```bash
# Audit collection schema, IDF modifier, payload filter indexes, and QueryRequest structure
qdrant-preflight check \
  --url https://your-cluster.cloud.qdrant.io:6333 \
  --collection your_collection \
  --sparse-name bm25 \
  --request path/to/query_request.json \
  --output results/check.json

# Run a read-only DBSF / RRF candidate-depth sweep on dev queries
qdrant-preflight sweep \
  --url https://your-cluster.cloud.qdrant.io:6333 \
  --collection your_collection \
  --dense-name dense \
  --sparse-name bm25 \
  --queries path/to/dev_queries.json \
  --depths 50 200 --ks 2 20 61 --limit 10 \
  --output results/sweep.json
```

If your sparse encoder already applies term weights (for example SPLADE), pass `--encoder-includes-idf`. Set `QDRANT_API_KEY` in the environment when authenticating against Qdrant Cloud or a secured server.

### Using `qdrant_workshop` Directly in Python

Install into your project (`pip install -e path/to/qdrant-agentic-retrieval-workshop`) and import the deterministic checks directly in your tests or retrieval loop:

```python
from qdrant_client import QdrantClient
from qdrant_workshop import compute_qpp_signals, oracle_ceiling, preflight_hybrid_search

client = QdrantClient(url="http://localhost:6333")
findings = preflight_hybrid_search(client, "your_collection", "bm25", query_request=req)
assert not any(f.level == "error" for f in findings)

qpp = compute_qpp_signals(dense_hits, sparse_hits=sparse_hits, fused_hits=fused_hits)
if qpp.weak_retrieval:
    # Widen candidate depth, relax filters, or trigger a fallback query before LLM synthesis
    ...
```

---

## Using This Repo & Skills in Your Coding IDE

Open this repository in **Claude Code**, **OpenAI Codex**, **Cursor**, **VS Code / Copilot**, or **Antigravity** to get both repo-level rules and portable [`agentskills.io`](https://agentskills.io/) skills out of the box:

| IDE / Tool | Skill Paths | Auto-Loaded Configs & Invocation |
| --- | --- | --- |
| **Claude Code** | [`.claude/skills/`](.claude/skills/my-qdrant-search-check/SKILL.md) (`~/.claude/skills/`) | [`CLAUDE.md`](CLAUDE.md) + [`.mcp.json`](.mcp.json) · invoke `/skill-name` or `/plugin install qdrant-advisor@qdrant` |
| **OpenAI Codex CLI / IDE** | [`.agents/skills/`](.agents/skills/my-qdrant-search-check/SKILL.md) (`$HOME/.agents/skills/`) | [`AGENTS.md`](AGENTS.md) + [`.codex/config.toml`](.codex/config.toml) · invoke `$skill-name` or `/skills`; install via `$skill-installer` |
| **Cursor** | [`.agents/skills/`](.agents/skills/my-qdrant-search-check/SKILL.md) (`.cursor/skills/`) | [`AGENTS.md`](AGENTS.md) + [`.cursor/rules/qdrant.mdc`](.cursor/rules/qdrant.mdc) + [`.cursor/mcp.json`](.cursor/mcp.json) |
| **VS Code / GitHub Copilot** | [`.agents/skills/`](.agents/skills/my-qdrant-search-check/SKILL.md) (`.github/skills/`) | [`.github/copilot-instructions.md`](.github/copilot-instructions.md) + [`.vscode/settings.json`](.vscode/settings.json) + [`.vscode/mcp.json`](.vscode/mcp.json) |
| **Antigravity / Gemini CLI** | [`.agents/skills/`](.agents/skills/my-qdrant-search-check/SKILL.md) (`.gemini/skills/`) | [`AGENTS.md`](AGENTS.md) (plus `qdrant-docs`/`qdrant-cloud` in `mcp_config.json` per [`docs/MCP_AND_CI_SETUP.md`](docs/MCP_AND_CI_SETUP.md)) |

### Quick Skill & CLI Setup (2 Minutes)

1. Create and select `.venv` (`python3 -m venv .venv && source .venv/bin/activate && pip install -e ".[dev]"`). In VS Code/Cursor, pick `.venv/bin/python` via **Python: Select Interpreter** (preconfigured in [`.vscode/settings.json`](.vscode/settings.json)).
2. Verify your CLI & agent setup in one command:
   - Offline tests: `pytest -q`
   - Claude Code: run `claude` in the repo root (`/mcp` shows `qdrant-docs` and `qdrant-cloud`)
   - Codex CLI: run `codex mcp list` and `codex` in the repo root (approve project config if prompted)
3. Install official skills across any tool with one command (`npx skills` by Vercel):
   ```bash
   npx skills add qdrant/skills/meta/qdrant-advisor
   npx skills add anthropics/skills --skill skill-creator
   ```

### Example Prompts to Leverage This Repo in Your IDE

- **Refactor a retriever safely:**
  > *"Follow `AGENTS.md` and use `qdrant-docs` MCP to rewrite my `client.search()` calls into a single `client.query_points()` call with `Prefetch` (ACORN + per-tenant `IdfCorpusParams`) and root `FusionQuery(DBSF)`."*
- **Audit an existing collection & query:**
  > *"Export our production `QueryRequest` to JSON and run `qdrant-preflight check --strict` against our collection. Explain every warning/error using `docs/PREFLIGHT_CHECKS.md` and propose fixes."*
- **Add a deterministic QPP gate:**
  > *"Wrap our retrieval step with `qdrant_workshop.compute_qpp_signals()` (like `labs/lab2_qpp_agent_loop.py`) so weak retrieval retries with wider `Prefetch.limit` before calling the LLM."*
- **Audit a benchmark script:**
  > *"Review our eval script against `docs/BENCHMARK_DISCIPLINE.md` and `labs/lab3_broken_benchmark.py` for `# A`–`# F` issues (`GREEN` readiness, cold/warm separation, `p50`/`p99`, `dev`/`heldout` split, raw JSONL)."*

---

## Documentation

- [`AGENTS.md`](AGENTS.md) — Rules for coding agents working on Qdrant retrieval code and benchmarks.
- [`docs/PREFLIGHT_CHECKS.md`](docs/PREFLIGHT_CHECKS.md) — Every preflight finding `code`, severity level, underlying Qdrant behavior, and remediation.
- [`docs/AGENTIC_ARCHITECTURE.md`](docs/AGENTIC_ARCHITECTURE.md) — `query_points()` multi-stage retrieval, QPP gating, shard fan-out math, reranker oracle ceiling, and Qdrant `v1.19`–`v1.20+` storage/quantization settings.
- [`docs/BENCHMARK_DISCIPLINE.md`](docs/BENCHMARK_DISCIPLINE.md) — Six failure modes in agent-written benchmarks and how to prevent them.
- [`docs/MCP_AND_CI_SETUP.md`](docs/MCP_AND_CI_SETUP.md) — Wiring Qdrant MCP servers and running `qdrant-preflight` as a GitHub Actions PR gate.
- [`labs/README.md`](labs/README.md) — Quick command sheet for running the labs during a 30–45 minute workshop.

---

## Repository Layout

| Path | Contents |
| --- | --- |
| `AGENTS.md` / `CLAUDE.md` | Agent specifications referencing `qdrant-advisor`, Query API, and eval rules |
| `.agents/skills/` / `.claude/skills/` | Portable starter skills (`SKILL.md`, `scripts/`, `references/`, `agents/openai.yaml`) + forked audit skill |
| `.mcp.json` / `.cursor/` / `.codex/` / `.vscode/` | Pre-wired Qdrant Docs & Cloud MCP servers + VS Code/Cursor `pytest` settings |
| `qdrant_workshop/preflight.py` | Collection health, IDF, filter index, and `QueryRequest` AST checks |
| `qdrant_workshop/qpp.py` | Deterministic Query Performance Prediction (`compute_qpp_signals`) |
| `qdrant_workshop/evals.py` | `ndcg`, `oracle_ceiling`, `paired_interval`, `run_sweep`, query validation |
| `qdrant_workshop/fixtures.py` | Deterministic encoder and collection seeding helpers for the labs |
| `qdrant_workshop/cli.py` | `qdrant-preflight` CLI entrypoint (`check`, `sweep`, `--strict`) |
| `labs/` | Runnable Lab 0–3 scripts, `SKILL_EXERCISE.md`, and JSON artifacts |
| `docs/` | Reference documentation for checks, architecture, benchmarks, MCP, and CI |
| `tests/test_workshop.py` | Offline unit and lab integration tests |

---

## Scope & Qdrant References

- The `labs/` scripts use small, deterministic 8-dimensional vectors so the workshop runs reliably without downloads or GPU access.
- For full BEIR SciFact benchmarking (`5,183` abstracts, `sentence-transformers/all-MiniLM-L6-v2` + `Qdrant/bm25`, `150/150` dev/held-out split, and committed CSV/metadata), see [`inamdarmihir/qdrant-hybrid-preflight`](https://github.com/inamdarmihir/qdrant-hybrid-preflight).
- Ecosystem references: [Agent Skills Spec (`agentskills.io`)](https://agentskills.io/) · [Qdrant Skills](https://github.com/qdrant/skills) · [Anthropic Skills](https://github.com/anthropics/skills) · [OpenAI Codex Skills](https://developers.openai.com/codex/skills) · [Uber Agent Skills Blog](https://www.uber.com/us/en/blog/optimizing-ubers-agent-skills/).
- Qdrant resources: [Documentation](https://qdrant.tech/documentation/) · [Frameworks](https://qdrant.tech/documentation/frameworks/) · [Agentic Benchmarking](https://qdrant.tech/blog/agentic-benchmarking/) · [Qdrant 1.20 Performance](https://qdrant.tech/blog/qdrant-1.20-performance/).
- License: [MIT](LICENSE).
