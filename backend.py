import os
import sys

import anthropic

MCP_URL = os.environ.get("HARBOURLEAF_MCP_URL", "https://mcp.harbourleafcrm.com/mcp")
QUESTION = " ".join(sys.argv[1:]) or "What's the next step on deal HL-2047, and who is the contact?"

client = anthropic.Anthropic()

response = client.beta.messages.create(
    model="claude-haiku-5-5",
    max_tokens=16000,
    betas=["mcp-client-2026-09-15"],
    mcp_servers=[
        {
            "type": "url",
            "url": MCP_URL,
            "name": "harbourleaf-crm",
            "authorization_token": os.environ["HARBOURLEAF_MCP_TOKEN"],
        }
    ],
    tools=[
        {
            "type": "mcp_toolset",
            "mcp_server_name": "harbourleaf-crm",
            "default_config": {"enabled": False},
            "configs": {"find_contact": {"enabled": True}, "get_deal": {"enabled": True}},
        }
    ],
    messages=[{"role": "user", "content": QUESTION}],
)

for block in response.content:
    if block.type == "mcp_tool_use":
        print(f"mcp_tool_use {block.server_name}.{block.name} {block.input}")
    elif block.type == "mcp_tool_result":
        print(f"mcp_tool_result is_error={block.is_error}")
    elif block.type == "text":
        print(block.text)
