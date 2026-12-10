# MCP & GitHub Actions CI Setup

## 1. Wire Qdrant MCP Servers into Your Coding Agent

### Live Docs MCP (Zero Sign-In)

```bash
claude mcp add qdrant-docs --transport http https://search.qdrant.tech/mcp
```

Or add to `.mcp.json` / Cursor / Antigravity MCP config:

```json
{
  "mcpServers": {
    "qdrant-docs": {
      "type": "http",
      "url": "https://search.qdrant.tech/mcp"
    }
  }
}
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
