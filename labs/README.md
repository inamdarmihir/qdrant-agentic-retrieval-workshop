# Workshop Quick Command Sheet (45-Min Skills Session)

Run all commands from the repository root after `pip install -e ".[dev]"`.
Everything works **100% offline with `--memory`** (no Docker, GPU, or LLM API keys needed).

## Setup (60 Seconds)

```bash
python labs/lab0_seed.py --memory   # seeds agent_demo (healthy) + agent_demo_broken
pytest -q                           # expected: 9 passed
```

## Part 1 — Ground Your Agent & Run Before/After (`lab1`)

```bash
# Install Qdrant's progressive live Advisor skill across Claude / Codex / Cursor:
npx skills add qdrant/skills/meta/qdrant-advisor

# Or install Anthropic's official skill-creator:
npx skills add anthropics/skills --skill skill-creator

# Inspect what qdrant-advisor fetches live:
curl "https://skills.qdrant.tech/search?query=hybrid+idf"
curl -s https://qdrant.tech/llms.txt | head -n 25

# Run the skill-grounded Query API pipeline (id=2 Modifier.IDF ranks #1)
python labs/lab1_query_api.py --memory
```

## Part 2 — Verify Your Skill Automatically (`exit 2` vs. `exit 0`)

```bash
# Misconfigured setup (missing Modifier.IDF + nested fusion) -> exit 2
python -m qdrant_workshop.cli check --memory \
  --collection agent_demo_broken \
  --request labs/artifacts/bad-nested-fusion.json \
  --strict

# Skill-fixed setup -> exit 0
python -m qdrant_workshop.cli check --memory \
  --collection agent_demo \
  --request labs/artifacts/my-request.json
```

*(Pass `--output results/check.json` anytime to save a JSON report alongside stdout.)*

## Part 3 — Build & Test Your Own `SKILL.md` (5 Min)

- Universal skill (`agentskills.io` — Codex, Cursor, Copilot, OpenCode, Gemini CLI, Antigravity):
  [`.agents/skills/my-qdrant-search-check/SKILL.md`](../.agents/skills/my-qdrant-search-check/SKILL.md) (`scripts/verify_search.py`, `references/CHECK_RULES.md`, `agents/openai.yaml`)
- Claude Code skills:
  [`.claude/skills/my-qdrant-search-check/SKILL.md`](../.claude/skills/my-qdrant-search-check/SKILL.md) and forked audit [`.claude/skills/qdrant-preflight-audit/SKILL.md`](../.claude/skills/qdrant-preflight-audit/SKILL.md)
- Run the deterministic skill script directly:
  ```bash
  python .agents/skills/my-qdrant-search-check/scripts/verify_search.py
  ```
- 3-minute With-vs.-Without checklist: [`labs/SKILL_EXERCISE.md`](SKILL_EXERCISE.md)

## Bonus Deep Dives (Optional Take-Home)

```bash
python labs/lab2_qpp_agent_loop.py --memory   # tenant-safe QPP self-correction loop
python labs/lab3_broken_benchmark.py          # spot benchmark flaws #A–#F
python labs/lab3_fixed_benchmark.py           # fixed dev/heldout + cold/warm reference
```
