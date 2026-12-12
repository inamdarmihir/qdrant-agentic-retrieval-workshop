# Exercise: Build & Validate Your Own `SKILL.md` (4-Min Build + 3-Min Check)

Combines best practices from **`agentskills.io`**, **Anthropic (`anthropics/skills` & `skill-creator`)**, **OpenAI Codex (`developers.openai.com/codex/skills`)**, **Uber Engineering**, and **`github.com/qdrant/skills`**.

## 1. Open the Starter Template
- **Codex CLI/IDE, Cursor, VS Code Copilot, OpenCode, Gemini CLI, Antigravity:** [`.agents/skills/my-qdrant-search-check/SKILL.md`](../.agents/skills/my-qdrant-search-check/SKILL.md)
- **Claude Code:** [`.claude/skills/my-qdrant-search-check/SKILL.md`](../.claude/skills/my-qdrant-search-check/SKILL.md)

## 2. Pick One Real "Papercut" From Your Work
Choose a mistake your AI coding agent has made at least twice recently, for example:
- Missing `tenant_id` filter in Qdrant queries
- Calling deprecated `client.search()` instead of `client.query_points()`
- Forgetting to run `pytest -q` or `qdrant-preflight` before finishing

Keep these rules in mind:
1. **Write a crisp 3rd-person `description` ("what + when"):** LLMs tend to *under-trigger* skills — include exact trigger scenarios while staying concise (Claude caps `description + when_to_use` at `1,536` chars; Codex budgets `2%` / `8,000` chars for the entire skill catalog).
2. **Keep `SKILL.md` < 500 lines:** Move extra docs into `references/` and deterministic commands into `scripts/` (keep file references one level deep).
3. **Add an Error Recovery table:** Never write *"try again"* — map common failures to concrete fixes.
4. **Optional Pro Controls:**
   - Risky workflows (e.g., `/deploy`): add `disable-model-invocation: true` (Claude Code) or `policy.allow_implicit_invocation: false` in `agents/openai.yaml` (Codex).
   - Noisy multi-step checks: add `context: fork` (Claude Code) so logs stay out of your main chat.

## 3. Run the Script & 3-Minute "With vs. Without" Check
1. Run the deterministic Code Mode verification script first:
   ```bash
   python .agents/skills/my-qdrant-search-check/scripts/verify_search.py
   ```
2. Validate syntax if `skills-ref` is installed: `skills-ref validate .agents/skills/my-qdrant-search-check`
3. Test **5 real prompts + 2 near-misses** (prompts that should *not* trigger) with your skill **OFF** vs. **ON**.
4. Check whether tool errors dropped, turns dropped, and `pytest -q` / preflight passed on the first try.
5. **Ablation:** Delete any line the model already gets right without help!
6. *(Optional)* Use Anthropic's `skill-creator` (`npx skills add anthropics/skills --skill skill-creator`) for parallel A/B runs + `eval-viewer`, or explore `github.com/qdrant/skills/tree/main/evals`.
