# Exercise: Write & Check Your Own `SKILL.md` (4-Min Build + 3-Min Check)

Combines simple lessons from **`agentskills.io`**, **Anthropic (`anthropics/skills` & `skill-creator`)**, **OpenAI Codex (`developers.openai.com/codex/skills`)**, **Uber Engineering**, and **`github.com/qdrant/skills`**.

## 1. Open the Starter File
- **Codex CLI/IDE, Cursor, VS Code Copilot, OpenCode, Gemini CLI, Antigravity:** [`.agents/skills/my-qdrant-search-check/SKILL.md`](../.agents/skills/my-qdrant-search-check/SKILL.md)
- **Claude Code:** [`.claude/skills/my-qdrant-search-check/SKILL.md`](../.claude/skills/my-qdrant-search-check/SKILL.md)

## 2. Pick One Mistake Your AI Made Twice
Choose a bug your AI coding tool repeated recently, for example:
- Missing `tenant_id` filter in Qdrant queries
- Calling old `client.search()` instead of `client.query_points()`
- Forgetting to run `pytest -q` or `qdrant-preflight` before finishing

Keep these 4 simple rules in mind:
1. **Say WHAT it does + exact WHEN phrases:** Agents skip vague skills — write exact trigger words users type while keeping it short (Claude limit: `1,536` chars; Codex total catalog: `8K` chars).
2. **Keep `SKILL.md` under 500 lines:** Put extra docs in `references/` and check commands in `scripts/` (stay one folder deep).
3. **Always list real error fixes:** Never write *"try again"* — map each failure to the exact fix.
4. **Optional Safety Guardrails:**
   - Risky tasks (like `/deploy`): set `disable-model-invocation: true` (Claude Code) or `policy.allow_implicit_invocation: false` in `agents/openai.yaml` (Codex) so it only runs when you type it.
   - Noisy checks: set `context: fork` (Claude Code) to run in a separate helper so main chat stays clean.

## 3. Run the 1-Second Script & 3-Minute OFF-vs.-ON Check
1. Run the starter skill script first:
   ```bash
   python .agents/skills/my-qdrant-search-check/scripts/verify_search.py
   ```
2. Check syntax if `skills-ref` is installed: `skills-ref validate .agents/skills/my-qdrant-search-check`
3. Test **5 real tasks + 2 skip tests** (prompts where the skill should stay OFF) comparing **Skill OFF** vs. **Skill ON**.
4. Check if tool errors dropped, chats took fewer turns, and `pytest -q` / Preflight Gate passed on try `#1`.
5. **Trim extra lines:** Delete any rule the model already gets right on its own!
6. *(Optional)* Automate side-by-side checks with Anthropic's `skill-creator` (`npx skills add anthropics/skills --skill skill-creator`) or explore `github.com/qdrant/skills/tree/main/evals`.
