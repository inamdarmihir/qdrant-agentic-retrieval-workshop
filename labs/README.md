# Workshop Quick Command Sheet (45-Min Skills Session)

Run all commands from the repository root after `pip install -e ".[dev]"`.
Everything works **100% offline with `--memory`** (no Docker, GPU, or LLM API keys needed).

## Setup (60 Seconds)

```bash
python labs/lab0_seed.py --memory   # seeds agent_demo (healthy) + agent_demo_broken
pytest -q                           # expected: 8 passed
```

## Part 1 — Ground Your Agent & Run Before/After (`lab1`)

```bash
# Install Qdrant's progressive live Advisor skill (optional, requires Node.js)
npx skills add qdrant/skills/meta/qdrant-advisor

# Or inspect what the Advisor fetches live:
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
  --sparse-name bm25 \
  --request labs/artifacts/bad-nested-fusion.json \
  --strict --output results/check_fail.json

# Skill-fixed setup -> exit 0
python -m qdrant_workshop.cli check --memory \
  --collection agent_demo \
  --sparse-name bm25 \
  --request labs/artifacts/my-request.json \
  --bm25-avg-len 18.0 --measured-avg-len 18.0 \
  --labeled-query-count 50 \
  --strict --output results/check_ok.json
```

## Part 3 — Build & Test Your Own `SKILL.md` (5 Min)

- Edit the starter template: [`.cursor/skills/my-qdrant-search-check/SKILL.md`](../.cursor/skills/my-qdrant-search-check/SKILL.md)
- Follow the 3-minute With-vs.-Without check in [`labs/SKILL_EXERCISE.md`](SKILL_EXERCISE.md)

## Bonus Deep Dives (Optional Take-Home)

```bash
python labs/lab2_qpp_agent_loop.py --memory   # tenant-safe QPP self-correction loop
python labs/lab3_broken_benchmark.py          # spot benchmark flaws #A–#F
python labs/lab3_fixed_benchmark.py           # fixed dev/heldout + cold/warm reference
```
