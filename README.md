<p align="center">
  <a href="https://github.com/inamdarmihir/qdrant-agentic-retrieval-workshop">
    <img src="docs/assets/banner.svg" width="840" alt="Before Your Coding Agent Tunes Retrieval, Run a Preflight">
  </a>
</p>

<p align="center">
  <a href="https://github.com/inamdarmihir/qdrant-agentic-retrieval-workshop/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/inamdarmihir/qdrant-agentic-retrieval-workshop/ci.yml?branch=main&label=CI&color=6047FF&style=flat-square" alt="CI"></a>
  <img src="https://img.shields.io/badge/Qdrant-v1.20%2B-DC244C?style=flat-square" alt="Qdrant v1.20+">
  <img src="https://img.shields.io/badge/Python-3.10%2B-0B0F19?style=flat-square" alt="Python 3.10+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-DC244C?style=flat-square" alt="License: MIT"></a>
</p>

<p align="center">
  <a href="#quick-setup-30-seconds">Setup</a> ·
  <a href="#live-demo-commands-run-in-order">Live Demo Steps</a> ·
  <a href="#real-industry-datasets">Real Data</a> ·
  <a href="#use-in-your-coding-ide">IDE &amp; Skills</a> ·
  <a href="#use-on-your-own-qdrant-collection">Your Collection</a>
</p>

---

# Before Your Coding Agent Tunes Retrieval, Run a Preflight

Companion repo for **Agentic CloudVerse, Kolkata** showing **one clean workflow**: pair **Agent Skills** ([`agentskills.io`](https://agentskills.io/), [`qdrant/skills`](https://github.com/qdrant/skills)) with a **1-second Preflight Gate** (`qdrant-preflight`) before tuning search.

- **One single lab:** [`labs/workshop_lab.py`](labs/workshop_lab.py) runs all 4 steps in order—zero fragmented scripts.
- **Real industry data:** Official Qdrant v1.20 docs ([`data/qdrant_docs_real.json`](data/qdrant_docs_real.json)) + real PubMed abstracts &amp; 50/50 human judgments from **BEIR SciFact** ([`data/scifact_sample.json`](data/scifact_sample.json)).
- **Zero downloads or Docker needed:** Everything works offline in `--memory` mode (`--url` optional for Docker/Cloud).

---

## Quick Setup (30 Seconds)

**macOS / Linux:**
```bash
git clone https://github.com/inamdarmihir/qdrant-agentic-retrieval-workshop.git
cd qdrant-agentic-retrieval-workshop
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

**Windows (PowerShell):**
```powershell
git clone https://github.com/inamdarmihir/qdrant-agentic-retrieval-workshop.git
cd qdrant-agentic-retrieval-workshop
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

*(Using `uv`? Run `uv venv && uv pip install -e ".[dev]"`.)*

### Run Everything at Once (Verify Setup)
```bash
pytest -q && python labs/workshop_lab.py
```
Expect `9 passed` and clean output for Steps 1–4 in ~3 seconds.

---

## Live Demo Commands (Run in Order)

Activate `.venv` once (`source .venv/bin/activate`), then run any step below in exact presentation order:

### Step 1 — Seed Real Docs &amp; BEIR SciFact Data
```bash
python labs/workshop_lab.py --step seed
```
Expected output:
```text
=== Step 1/4 · Seed Real Qdrant Docs + BEIR SciFact Data ===
Wrote artifacts to .../labs/artifacts (50 dev / 50 held-out SciFact claims)
Seeded: agent_demo (Qdrant docs + IDF), agent_demo_broken (Modifier.NONE), agent_scifact (250 PubMed abstracts)
```

### Demo 1 — Inspect Qdrant Skills First
```bash
curl -s "https://skills.qdrant.tech/search?query=hybrid+idf" | head -n 15
cat .agents/skills/my-qdrant-search-check/SKILL.md
```
Optional cross-IDE install (`qdrant-advisor` &amp; Anthropic's `skill-creator`):
```bash
npx skills add qdrant/skills/meta/qdrant-advisor
npx skills add anthropics/skills --skill skill-creator
```

### Step 2 — Run the 1-Second Preflight Gate (`exit 2` Red vs. `exit 0` Green)

**Red Light (`exit 2` — catches broken setup before tuning):**
```bash
python -m qdrant_workshop.cli check --memory \
  --collection agent_demo_broken \
  --request labs/artifacts/bad-nested-fusion.json \
  --strict
echo "exit=$?"
```
Flags: `ERROR idf_missing`, `WARNING nested_fusion`, and `WARNING undersized_prefetch_limit` → `exit=2`.

**Green Light (`exit 0` — safe to tune):**
```bash
python -m qdrant_workshop.cli check --memory \
  --collection agent_demo \
  --request labs/artifacts/my-request.json
echo "exit=$?"
```
Or run both checks together via the single lab:
```bash
python labs/workshop_lab.py --step preflight
```

### Step 3 — Clean Hybrid Query + Tenant-Safe Check
```bash
python labs/workshop_lab.py --step query
```
*(Add `--boost-recency` to chain Stage-3 `FormulaQuery` exponential decay in the same round-trip.)*

Expected top hit:
```text
  1. id=2 score=1.5609 | IDF Modifier for Sparse Vectors (https://qdrant.tech/documentation/manage-data/indexing/#idf-modifier)
  2. id=6 score=1.0624 | Per-Tenant IDF Scoring Statistics (https://qdrant.tech/documentation/manage-data/multitenancy/#per-tenant-scoring-statistics)
  3. id=5 score=0.9884 | Multitenancy: Partition by Payload (https://qdrant.tech/documentation/manage-data/multitenancy/#partition-by-payload)
```
Followed by the QPP self-check (`Attempt 1 weak=True -> Attempt 2 weak=False`, keeping `tenant_id` intact).

### Step 4 — Evaluate on 50/50 Real BEIR SciFact + Run Skill Check
```bash
python labs/workshop_lab.py --step eval
python .agents/skills/my-qdrant-search-check/scripts/verify_search.py
```
Expected Step 4 summary (`results/scifact_heldout.jsonl` saved automatically):
```text
  dev(50) tuned best_depth=10 | heldout(50): cold_p50=... warm_p50=... warm_p99=...
  nDCG@5 -> hybrid_dbsf=0.7942 oracle_ceiling=0.8634 (dense=0.4225, bm25_idf=0.8973)
  [OK] pytest passed
  [OK] agent_demo preflight passed (exit 0)
  [OK] agent_demo_broken caught misconfiguration (exit 2)
```
For the 4-minute skill build &amp; 3-minute OFF-vs.-ON exercise, see [`labs/SKILL_EXERCISE.md`](labs/SKILL_EXERCISE.md).

---

## Real Industry Datasets

| Dataset | Source | What It Tests | Collection &amp; Artifacts |
| --- | --- | --- | --- |
| **Official Qdrant Docs** | [`qdrant.tech/documentation`](https://qdrant.tech/documentation/) ([`data/qdrant_docs_real.json`](data/qdrant_docs_real.json)) | Hybrid DBSF, `Modifier.IDF`, multitenancy, payload indexes, `FormulaQuery` | `agent_demo`, `agent_demo_broken` |
| **BEIR SciFact (250 Abstracts, 50/50 Split)** | [`mteb/scifact`](https://huggingface.co/datasets/mteb/scifact) ([`data/scifact_sample.json`](data/scifact_sample.json)) | Rare biomedical terms (`IDF`), `GREEN` readiness, cold/warm `p50`/`p99`, dev/held-out discipline | `agent_scifact`, `labs/artifacts/dev.json` (`50`), `heldout.json` (`50`) |

- For full 5,183-abstract MiniLM + FastEmbed BM25 SciFact benchmarks, see [`inamdarmihir/qdrant-hybrid-preflight`](https://github.com/inamdarmihir/qdrant-hybrid-preflight).

---

## Use in Your Coding IDE

Open this repo in any major coding tool to load repo guardrails (`AGENTS.md`), MCP servers, and starter `SKILL.md` skills automatically:

| Tool | Skill Folder | Loaded Rules &amp; Invoke |
| --- | --- | --- |
| **Claude Code** | [`.claude/skills/`](.claude/skills/my-qdrant-search-check/SKILL.md) | [`CLAUDE.md`](CLAUDE.md) + [`.mcp.json`](.mcp.json) · `/qdrant-preflight-audit` |
| **Codex CLI / IDE** | [`.agents/skills/`](.agents/skills/my-qdrant-search-check/SKILL.md) | [`AGENTS.md`](AGENTS.md) + [`.codex/config.toml`](.codex/config.toml) · `$my-qdrant-search-check` |
| **Cursor** | [`.agents/skills/`](.agents/skills/my-qdrant-search-check/SKILL.md) | [`AGENTS.md`](AGENTS.md) + [`.cursor/rules/qdrant.mdc`](.cursor/rules/qdrant.mdc) + [`.cursor/mcp.json`](.cursor/mcp.json) |
| **VS Code Copilot** | [`.agents/skills/`](.agents/skills/my-qdrant-search-check/SKILL.md) | [`copilot-instructions.md`](.github/copilot-instructions.md) + [`.vscode/mcp.json`](.vscode/mcp.json) |
| **Antigravity / Gemini** | [`.agents/skills/`](.agents/skills/my-qdrant-search-check/SKILL.md) | [`AGENTS.md`](AGENTS.md) · MCP setup in [`docs/MCP_AND_CI_SETUP.md`](docs/MCP_AND_CI_SETUP.md) |

---

## Use on Your Own Qdrant Collection

Export any `models.QueryRequest` to JSON (`Path("query_request.json").write_text(req.model_dump_json(indent=2))`) and run **read-only** checks against Docker or Qdrant Cloud:

```bash
# Optional: start local Docker Qdrant v1.20+
docker run -d --name qdrant-lab -p 6333:6333 qdrant/qdrant:latest
export QDRANT_URL="http://localhost:6333"
# Or Qdrant Cloud: export QDRANT_URL="https://<cluster>.cloud.qdrant.io:6333" QDRANT_API_KEY="..."

# Audit schema, IDF modifier, payload filter indexes & QueryRequest structure
qdrant-preflight check \
  --url "$QDRANT_URL" \
  --collection your_collection \
  --sparse-name bm25 \
  --request path/to/query_request.json \
  --strict \
  --output results/check.json

# Run a dev-set DBSF / RRF candidate-depth sweep (writes JSON report)
qdrant-preflight sweep \
  --url "$QDRANT_URL" \
  --collection your_collection \
  --queries labs/artifacts/dev.json \
  --depths 10 20 40 \
  --limit 5 \
  --output results/sweep.json
```

### Python SDK Quick Usage
```python
from qdrant_client import QdrantClient
from qdrant_workshop import compute_qpp_signals, preflight_hybrid_search

client = QdrantClient(url="http://localhost:6333")
findings = preflight_hybrid_search(client, "your_collection", "bm25", query_request=req)
assert not any(f.level == "error" for f in findings)

qpp = compute_qpp_signals(dense_hits, sparse_hits=sparse_hits, fused_hits=fused_hits)
if qpp.weak_retrieval:
    # Widen candidate depth without dropping tenant_id
    ...
```

---

## Documentation &amp; Layout

- [`labs/README.md`](labs/README.md) — Compact 1-page terminal cheat sheet for the single lab.
- [`labs/SKILL_EXERCISE.md`](labs/SKILL_EXERCISE.md) — 4-minute skill build + 3-minute validation checklist.
- [`docs/PREFLIGHT_CHECKS.md`](docs/PREFLIGHT_CHECKS.md) — Every finding code (`idf_missing`, `nested_fusion`, etc.), Red/Green exit codes, and fix.
- [`docs/AGENTIC_ARCHITECTURE.md`](docs/AGENTIC_ARCHITECTURE.md) — `query_points()` multi-stage fusion, QPP gating, and Qdrant `v1.20+` settings.
- [`docs/BENCHMARK_DISCIPLINE.md`](docs/BENCHMARK_DISCIPLINE.md) — Six benchmark mistakes coding agents make and how to prevent them.
- [`docs/MCP_AND_CI_SETUP.md`](docs/MCP_AND_CI_SETUP.md) — Qdrant MCP servers and GitHub Actions CI gate ([`.github/workflows/preflight-gate.yml`](.github/workflows/preflight-gate.yml)).

| Path | Contents |
| --- | --- |
| `data/` | Real curated Qdrant docs (`qdrant_docs_real.json`) &amp; BEIR SciFact (`scifact_sample.json`) |
| `labs/` | Single unified lab (`workshop_lab.py`), command sheet, skill exercise &amp; JSON artifacts |
| `qdrant_workshop/` | `preflight.py`, `qpp.py`, `evals.py`, `fixtures.py`, `cli.py` (`qdrant-preflight`) |
| `.agents/skills/` &amp; `.claude/skills/` | Cross-IDE `SKILL.md` templates, verification scripts &amp; error recovery reference |
| `tests/test_workshop.py` | Offline unit and end-to-end lab integration suite |

License: [MIT](LICENSE) · Links: [`agentskills.io`](https://agentskills.io/) · [`qdrant/skills`](https://github.com/qdrant/skills) · [`anthropics/skills`](https://github.com/anthropics/skills) · [`openai/skills`](https://github.com/openai/skills) · [Uber Agent Skills Blog](https://www.uber.com/us/en/blog/optimizing-ubers-agent-skills/).
