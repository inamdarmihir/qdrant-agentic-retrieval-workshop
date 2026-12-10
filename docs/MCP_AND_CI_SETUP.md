# MCP & GitHub Actions CI Setup

## 1. Wire Qdrant MCP Servers & Official Skills

This repository includes [`.mcp.json`](../.mcp.json) at the root so Claude Code, Cursor, and Antigravity connect automatically to:

- **`qdrant-docs`** (`https://search.qdrant.tech/mcp`, zero auth: `list_docs`, `search_docs`, `get_page`, `search_snippets`)
- **`qdrant-cloud`** (`https://api.cloud.qdrant.io/mcp`, OAuth cluster, serverless, and backup management)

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
