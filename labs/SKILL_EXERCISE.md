# Part 3 Exercise: Build & Validate Your Own `SKILL.md` (5 Minutes)

Inspired by **Uber's Agent Skills Playbook** and **`github.com/qdrant/skills`**.

## 1. Open the Starter Template
Open [`.cursor/skills/my-qdrant-search-check/SKILL.md`](../.cursor/skills/my-qdrant-search-check/SKILL.md) (or copy it to `~/.claude/skills/` / `~/.codex/skills/`).

## 2. Pick One Real "Papercut" From Your Work
Choose a mistake your AI coding agent has made at least twice recently, for example:
- Missing `tenant_id` filter in Qdrant queries
- Calling deprecated `client.search()` instead of `client.query_points()`
- Forgetting to run `pytest -q` or `qdrant-preflight` before finishing

Keep the file **under 500 lines**, include **1 concrete verification command**, and add an **Error Recovery table** (never write *"try again"*).

## 3. Run a 3-Minute "With vs. Without" Check
Test **5 real prompts** with your skill **OFF** vs. **ON**:
1. Did the agent make fewer tool/API errors?
2. Did it finish in fewer turns?
3. Did `pytest -q` and `qdrant-preflight check --strict` pass on the first try?
4. **Ablation:** Delete any line the model already gets right without help — shorter skills beat bloated prompts!
