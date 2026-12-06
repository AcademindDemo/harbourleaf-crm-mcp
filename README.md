# Harbourleaf CRM MCP server

This is a demo for Academind's Claude Certified Developer course; the concepts are the same in any language Anthropic's SDKs serve.

Harbourleaf's sales team wants its CRM in Claude Code and Claude, its support bot needs it, and follow-up emails should be written the Harbourleaf way. All data here (Harbourleaf, its team, customers and deals) is made up.

`server.py` is one MCP server, `harbourleaf-crm`, built with the official [MCP Python SDK](https://py.sdk.modelcontextprotocol.io/). It offers four tools (`find_contact`, `get_deal`, `update_deal`, `delete_note`), one resource (the pipeline report, `crm://pipeline-report`) and one prompt (`draft_follow_up`). `crm.py` is a small in-memory CRM standing in for Harbourleaf's real one.

## Run it

You need [uv](https://docs.astral.sh/uv/). The server speaks stdio:

```sh
uv run server.py
```

Set `HARBOURLEAF_CRM_OFFLINE=1` to make the CRM unreachable.

## Use it from Claude Code

`.mcp.json` registers the server for Claude Code, which starts it as a subprocess over stdio:

```sh
claude -p "What's Nora Lindqvist's email address?" --strict-mcp-config --mcp-config .mcp.json --allowedTools mcp__harbourleaf-crm
```
