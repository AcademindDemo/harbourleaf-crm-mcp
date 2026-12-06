# Harbourleaf CRM MCP server

This is a demo for Academind's Claude Certified Developer course; the concepts are the same in any language Anthropic's SDKs serve.

Harbourleaf's sales team wants its CRM in Claude Code and Claude, its support bot needs it, and follow-up emails should be written the Harbourleaf way. All data here (Harbourleaf, its team, customers and deals) is made up.

This first version is the starting point: one app (`app.py`) with `find_contact` as a plain Messages API tool, backed by a small in-memory CRM (`crm.py`).

## Run it

You need [uv](https://docs.astral.sh/uv/) and your own Anthropic API key.

```sh
export ANTHROPIC_API_KEY=...    # your own key
uv run app.py "What's Nora's email address?"
```

Set `HARBOURLEAF_CRM_OFFLINE=1` to make the CRM unreachable.
