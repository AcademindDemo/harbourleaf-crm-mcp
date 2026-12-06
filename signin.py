import asyncio
import os
from urllib.parse import parse_qs, urlparse

import httpx2
from pydantic import AnyUrl

from mcp import Client
from mcp.client.auth import AuthorizationCodeResult, OAuthClientProvider
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.auth import OAuthClientMetadata

MCP_URL = os.environ.get("HARBOURLEAF_MCP_URL", "http://localhost:8000/mcp")
EMAIL, PASSWORD = "priya@harbourleaf.com", "priya-demo"


class MemoryStorage:
    tokens = client_info = None

    async def get_tokens(self):
        return self.tokens

    async def set_tokens(self, tokens):
        print(f"  token granted, scope: {tokens.scope}")
        self.tokens = tokens

    async def get_client_info(self):
        return self.client_info

    async def set_client_info(self, client_info):
        self.client_info = client_info


class ScriptedSignIn:
    async def open_browser(self, authorization_url):
        print(f"  sign-in as {EMAIL}, asking for scope: {parse_qs(urlparse(authorization_url).query)['scope'][0]}")
        async with httpx2.AsyncClient() as browser:
            login_page = await browser.get(authorization_url)
            login_url = login_page.headers["location"]
            state = parse_qs(urlparse(login_url).query)["state"][0]
            signed_in = await browser.post(login_url, data={"email": EMAIL, "password": PASSWORD, "state": state})
        self.callback = parse_qs(urlparse(signed_in.headers["location"]).query)

    async def wait_for_callback(self):
        return AuthorizationCodeResult(
            code=self.callback["code"][0],
            state=self.callback["state"][0],
            iss=self.callback["iss"][0] if "iss" in self.callback else None,
        )


async def show_challenge(response):
    if response.status_code in (401, 403):
        print(f"  {response.status_code} WWW-Authenticate: {response.headers['www-authenticate']}")


async def call(client, tool, arguments):
    print(f"> {tool} {arguments}")
    result = await client.call_tool(tool, arguments)
    print(f"  {'error: ' if result.is_error else ''}{result.content[0].text}")


async def main():
    sign_in = ScriptedSignIn()
    oauth = OAuthClientProvider(
        server_url=MCP_URL,
        client_metadata=OAuthClientMetadata(client_name="Harbourleaf demo client", redirect_uris=[AnyUrl("http://localhost:3030/callback")]),
        storage=MemoryStorage(),
        redirect_handler=sign_in.open_browser,
        callback_handler=sign_in.wait_for_callback,
    )
    async with httpx2.AsyncClient(auth=oauth, event_hooks={"response": [show_challenge]}) as http_client:
        async with Client(streamable_http_client(MCP_URL, http_client=http_client)) as client:
            await call(client, "find_contact", {"query": "Lindqvist"})
            await call(client, "get_deal", {"deal_id": "HL-2047"})
            await call(client, "update_deal", {"deal_id": "HL-2047", "stage": "Negotiation"})
            await call(client, "get_deal", {"deal_id": "HL-2051"})


asyncio.run(main())
