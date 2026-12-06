import httpx2
from mcp.server.auth.provider import AccessToken, TokenVerifier
from starlette.datastructures import Headers
from starlette.responses import Response

WRITE_SCOPE = "deals:write"


class IntrospectionVerifier(TokenVerifier):
    def __init__(self, introspection_url):
        self.introspection_url = introspection_url

    async def verify_token(self, token):
        async with httpx2.AsyncClient() as client:
            response = await client.post(self.introspection_url, data={"token": token})
        data = response.json()
        if not data["active"]:
            return None
        return AccessToken(
            token=token,
            client_id=data["client_id"],
            scopes=data["scope"].split(),
            expires_at=data["exp"],
            resource=data["aud"],
            subject=data["sub"],
        )


class WriteScopeChallenge:
    def __init__(self, app, verifier, resource_metadata_url):
        self.app = app
        self.verifier = verifier
        self.resource_metadata_url = resource_metadata_url

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and await self.lacks_write_scope(Headers(scope=scope)):
            challenge = f'Bearer error="insufficient_scope", scope="{WRITE_SCOPE}", resource_metadata="{self.resource_metadata_url}"'
            return await Response(status_code=403, headers={"WWW-Authenticate": challenge})(scope, receive, send)
        await self.app(scope, receive, send)

    async def lacks_write_scope(self, headers):
        tool = headers.get("mcp-name")
        writes = tool in ("update_deal", "delete_note")
        if headers.get("mcp-method") != "tools/call" or not writes:
            return False
        token = await self.verifier.verify_token(headers.get("authorization", "").removeprefix("Bearer "))
        return token is not None and WRITE_SCOPE not in token.scopes
