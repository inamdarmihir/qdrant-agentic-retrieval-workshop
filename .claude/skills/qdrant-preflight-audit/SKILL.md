---
name: qdrant-preflight-audit
description: Run a read-only Qdrant collection and QueryRequest preflight audit in an isolated subagent. Use when explicitly invoking /qdrant-preflight-audit.
argument-hint: "[collection-name]"
disable-model-invocation: true
context: fork
allowed-tools: Read Grep Bash(python:*) Bash(python3:*)
---

# Read-Only Qdrant Preflight Audit

Audit collection `$ARGUMENTS` (default to `agent_demo` if no argument was supplied) without polluting the main conversation context.

1. Run the read-only preflight check against `$ARGUMENTS`:
   ```bash
   python -m qdrant_workshop.cli check --memory --collection "${ARGUMENTS:-agent_demo}" --request labs/artifacts/my-request.json --strict
   ```
2. Summarize all `error` and `warning` findings concisely with recommended fixes from `docs/PREFLIGHT_CHECKS.md`.
3. Never mutate collections during this audit.
