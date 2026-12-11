# MCP & GitHub Actions CI Setup

## 1. Wire Qdrant MCP Servers & Official Skills

This repository includes MCP and rule configs across major coding agents and IDEs:

- **Claude Code:** [`CLAUDE.md`](../CLAUDE.md) (`@AGENTS.md`) + [`.mcp.json`](../.mcp.json) (approve project MCP servers on first `claude` launch)
- **Codex CLI:** [`AGENTS.md`](../AGENTS.md) + [`.codex/config.toml`](../.codex/config.toml)
- **Cursor:** [`AGENTS.md`](../AGENTS.md) + [`.cursor/rules/qdrant.mdc`](../.cursor/rules/qdrant.mdc) + [`.cursor/mcp.json`](../.cursor/mcp.json) + [`.vscode/settings.json`](../.vscode/settings.json)
- **Antigravity:** [`AGENTS.md`](../AGENTS.md) (auto-loaded workspace rules). For MCP in Antigravity, add `qdrant-docs` and `qdrant-cloud` to `~/.gemini/config/mcp_config.json` (CLI) or `~/.gemini/antigravity/mcp_config.json` (IDE) using `"url"` (Antigravity does not auto-load `.mcp.json`).
- **VS Code / GitHub Copilot:** [`.github/copilot-instructions.md`](../.github/copilot-instructions.md) + [`AGENTS.md`](../AGENTS.md) + [`.vscode/mcp.json`](../.vscode/mcp.json) + [`.vscode/settings.json`](../.vscode/settings.json)

All of them connect to:

- **`qdrant-docs`** (`https://search.qdrant.tech/mcp`, zero auth: `list_docs`, `search_docs`, `get_page`, `search_snippets`)
- **`qdrant-cloud`** (`https://api.cloud.qdrant.io/mcp`, OAuth cluster, serverless, and backup management)

### Antigravity `mcp_config.json` Snippet

```json
{
  "mcpServers": {
    "qdrant-docs": { "url": "https://search.qdrant.tech/mcp" },
    "qdrant-cloud": { "url": "https://api.cloud.qdrant.io/mcp" }
  }
}
```

### Manual CLI Registration (for External Repos)

```bash
# Claude Code
claude mcp add qdrant-docs --transport http https://search.qdrant.tech/mcp
claude mcp add qdrant-cloud --transport http https://api.cloud.qdrant.io/mcp

# Codex CLI
codex mcp add qdrant-docs --url https://search.qdrant.tech/mcp
codex mcp add qdrant-cloud --url https://api.cloud.qdrant.io/mcp
```

### Install Qdrant Advisor Skill

```bash
npx skills add qdrant/skills/meta/qdrant-advisor
```

In Claude Code:

```text
/plugin marketplace add qdrant/skills
/plugin install qdrant-advisor@qdrant
```

### Live Docs MCP (Manual CLI)

```bash
claude mcp add qdrant-docs --transport http https://search.qdrant.tech/mcp
```

### Other Qdrant MCP Entry Points

- **Qdrant Cloud MCP:** Manage clusters, backups, and serverless spaces over OAuth ([docs](https://qdrant.tech/documentation/qdrant-mcp/)).
- **Open-Source `mcp-server-qdrant`:** Give coding or runtime agents persistent semantic memory backed by your own Qdrant collection ([docs](https://qdrant.tech/documentation/agentic-tools/)).

## 2. GitHub Actions Read-Only Preflight Gate

Copy [`.github/workflows/preflight-gate.yml`](../.github/workflows/preflight-gate.yml) and configure `vars.QDRANT_URL` + a **read-only** `secrets.QDRANT_READONLY_API_KEY`:

```bash
qdrant-preflight check \
  --url "$QDRANT_URL" \
  --collection prod_docs \
  --sparse-name bm25 \
  --request config/production_query.json \
  --strict \
  --output results/check.json
```

- Exit code `2` blocks the PR automatically whenever a critical schema/query issue (`idf_missing`, `sparse_missing`)—or any warning when `--strict` is set (`nested_fusion`, `unindexed_filter_field`, `optimiser_not_green`)—is detected.
