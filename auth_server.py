import secrets
import time

import uvicorn
from mcp.server.auth.provider import AccessToken, AuthorizationCode, OAuthAuthorizationServerProvider, construct_redirect_uri
from mcp.server.auth.routes import create_auth_routes
from mcp.server.auth.settings import AuthSettings, ClientRegistrationOptions
from mcp.shared.auth import OAuthToken
from starlette.applications import Starlette
from starlette.responses import HTMLResponse, JSONResponse, RedirectResponse
from starlette.routing import Route

ISSUER = "http://localhost:9000"
SCOPES = ["contacts:read", "deals:write"]
ACCOUNTS = {
    "priya@harbourleaf.com": {"user": "priya", "password": "priya-demo", "scopes": {"contacts:read", "deals:write"}},
    "marco@harbourleaf.com": {"user": "marco", "password": "marco-demo", "scopes": {"contacts:read"}},
}


class HarbourleafSignIn(OAuthAuthorizationServerProvider):
    def __init__(self):
        self.clients = {}
        self.pending = {}
        self.codes = {}
        self.tokens = {}

    async def get_client(self, client_id):
        return self.clients.get(client_id)

    async def register_client(self, client_info):
        self.clients[client_info.client_id] = client_info.model_copy(update={"scope": " ".join(SCOPES)})

    async def authorize(self, client, params):
        state = secrets.token_urlsafe(16)
        self.pending[state] = (client.client_id, params)
        return f"{ISSUER}/login?state={state}"

    def sign_in(self, email, password, state):
        account = ACCOUNTS.get(email)
        if account is None or account["password"] != password:
            return None
        client_id, params = self.pending.pop(state)
        code = secrets.token_urlsafe(24)
        self.codes[code] = AuthorizationCode(
            code=code,
            client_id=client_id,
            scopes=[scope for scope in params.scopes or [] if scope in account["scopes"]],
            expires_at=time.time() + 300,
            code_challenge=params.code_challenge,
            redirect_uri=params.redirect_uri,
            redirect_uri_provided_explicitly=params.redirect_uri_provided_explicitly,
            resource=params.resource,
            subject=account["user"],
        )
        return construct_redirect_uri(str(params.redirect_uri), code=code, state=params.state)

    async def load_authorization_code(self, client, authorization_code):
        return self.codes.get(authorization_code)

    async def exchange_authorization_code(self, client, authorization_code):
        del self.codes[authorization_code.code]
        token = secrets.token_urlsafe(32)
        self.tokens[token] = AccessToken(
            token=token,
            client_id=client.client_id,
            scopes=authorization_code.scopes,
            expires_at=int(time.time()) + 3600,
            resource=authorization_code.resource,
            subject=authorization_code.subject,
        )
        return OAuthToken(access_token=token, token_type="Bearer", expires_in=3600, scope=" ".join(authorization_code.scopes))

    async def load_access_token(self, token):
        access_token = self.tokens.get(token)
        if access_token is None or access_token.expires_at < time.time():
            return None
        return access_token

    async def load_refresh_token(self, client, refresh_token):
        return None

    async def exchange_refresh_token(self, client, refresh_token, scopes):
        raise NotImplementedError

    async def revoke_token(self, token):
        self.tokens.pop(token.token, None)


provider = HarbourleafSignIn()


async def login(request):
    if request.method == "GET":
        state = request.query_params["state"]
        return HTMLResponse(
            f'<h1>Sign in to Harbourleaf</h1><form method="post"><input type="hidden" name="state" value="{state}">'
            '<input name="email" placeholder="Email"><input name="password" type="password" placeholder="Password">'
            "<button>Sign in</button></form>"
        )
    form = await request.form()
    redirect = provider.sign_in(form["email"], form["password"], form["state"])
    if redirect is None:
        return HTMLResponse("Wrong email or password", status_code=401)
    return RedirectResponse(redirect, status_code=302)


async def introspect(request):
    form = await request.form()
    token = await provider.load_access_token(form["token"])
    if token is None:
        return JSONResponse({"active": False})
    return JSONResponse({
        "active": True,
        "client_id": token.client_id,
        "scope": " ".join(token.scopes),
        "exp": token.expires_at,
        "aud": token.resource,
        "sub": token.subject,
        "iss": ISSUER,
    })


settings = AuthSettings(
    issuer_url=ISSUER,
    resource_server_url=None,
    client_registration_options=ClientRegistrationOptions(enabled=True, valid_scopes=SCOPES, default_scopes=["contacts:read"]),
)
routes = create_auth_routes(provider, settings.issuer_url, client_registration_options=settings.client_registration_options)
app = Starlette(routes=[*routes, Route("/login", login, methods=["GET", "POST"]), Route("/introspect", introspect, methods=["POST"])])

if __name__ == "__main__":
    uvicorn.run(app, host="localhost", port=9000)
