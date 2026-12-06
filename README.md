# Harbourleaf CRM MCP server

This is a demo for Academind's Claude Certified Developer course; the concepts are the same in any language Anthropic's SDKs serve.

Harbourleaf's sales team wants its CRM in Claude Code and Claude, its support bot needs it, and follow-up emails should be written the Harbourleaf way. All data here (Harbourleaf, its team, customers and deals) is made up.

`server.py` is one MCP server, `harbourleaf-crm`, built with the official [MCP Python SDK](https://py.sdk.modelcontextprotocol.io/). It offers four tools (`find_contact`, `get_deal`, `update_deal`, `delete_note`), one resource (the pipeline report, `crm://pipeline-report`) and one prompt (`draft_follow_up`). `crm.py` is a small in-memory CRM standing in for Harbourleaf's real one.

## Run it

You need [uv](https://docs.astral.sh/uv/). The server speaks stdio:

```sh
HARBOURLEAF_API_KEY=hl_demo_priya_4c7d2e uv run server.py
```

Over stdio the server takes the caller from `HARBOURLEAF_API_KEY` (the demo keys are in `crm.py`). Set `HARBOURLEAF_CRM_OFFLINE=1` to make the CRM unreachable.

## Run it remotely with OAuth

Over Streamable HTTP the server is an OAuth resource server. `auth_server.py` is a made-up Harbourleaf sign-in service, the authorization server, and `signin.py` is a client that signs Priya in and calls the tools. Run each in its own terminal:

```sh
uv run auth_server.py
uv run server.py --http
uv run signin.py
```

Every token needs `contacts:read`. Moving a deal (`update_deal`) or deleting a note needs `deals:write`, which the server asks for with a `403 insufficient_scope` challenge, and the client then signs in again for it. Each tool still checks the record itself: Priya only sees her company's contacts and only her own deals.

## Use it from Claude Code

`.mcp.json` registers the server for Claude Code, which starts it as a subprocess over stdio and passes your `HARBOURLEAF_API_KEY` on:

```sh
export HARBOURLEAF_API_KEY=hl_demo_priya_4c7d2e
claude -p "What's Nora Lindqvist's email address?" --strict-mcp-config --mcp-config .mcp.json --allowedTools mcp__harbourleaf-crm
```
