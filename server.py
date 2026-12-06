import json
import logging
import os
import sys
from contextlib import contextmanager
from typing import Annotated, Literal

import uvicorn
from pydantic import Field

import crm
from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.routes import build_resource_metadata_url
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver.exceptions import ToolError
from resource_auth import IntrospectionVerifier, WriteScopeChallenge

MCP_URL = os.environ.get("HARBOURLEAF_MCP_URL", "http://localhost:8000/mcp")
AUTH_URL = os.environ.get("HARBOURLEAF_AUTH_URL", "http://localhost:9000")

verifier = IntrospectionVerifier(f"{AUTH_URL}/introspect")
mcp = MCPServer(
    "harbourleaf-crm",
    version="1.0.0",
    token_verifier=verifier,
    auth=AuthSettings(
        issuer_url=AUTH_URL,
        resource_server_url=MCP_URL,
        required_scopes=["contacts:read"],
        validate_token_resource=True,
    ),
)
log = logging.getLogger(__name__)


def current_user():
    token = get_access_token()
    user_id = token.subject if token else crm.API_KEYS.get(os.environ.get("HARBOURLEAF_API_KEY", ""))
    if user_id is None:
        raise ToolError("Set HARBOURLEAF_API_KEY to a valid Harbourleaf API key")
    return crm.USERS[user_id]


def own_deal(deal_id, user):
    deal = crm.find_deal(deal_id)
    if deal is None:
        raise ToolError(f"No deal {deal_id}")
    if deal["owner"] != user["name"]:
        raise ToolError(f"Deal {deal_id} belongs to {deal['owner']}, not {user['name']}, access refused")
    return deal


@contextmanager
def crm_reachable():
    try:
        yield
    except crm.CrmUnreachable:
        raise ToolError("Harbourleaf CRM is unreachable, try again shortly") from None


@mcp.tool()
def find_contact(
    query: Annotated[str, Field(description="Part of a name or an email address")],
    limit: Annotated[int | None, Field(description="Most contacts to return")] = None,
) -> str:
    """Looks up a Harbourleaf CRM contact by name or email."""
    user = current_user()
    log.info("find_contact query=%r limit=%r as %s", query, limit, user["name"])
    with crm_reachable():
        return json.dumps(crm.search_contacts(query, user["name"], limit))


@mcp.tool()
def get_deal(deal_id: Annotated[str, Field(description="Deal id such as HL-2047")]) -> str:
    """Gets a Harbourleaf deal with its notes."""
    user = current_user()
    log.info("get_deal deal_id=%r as %s", deal_id, user["name"])
    with crm_reachable():
        deal = own_deal(deal_id, user)
        return json.dumps({**deal, "notes": crm.deal_notes(deal_id)})


@mcp.tool()
def update_deal(
    deal_id: Annotated[str, Field(description="Deal id such as HL-2047")],
    stage: Annotated[Literal["Lead", "Proposal", "Negotiation", "Won", "Lost"], Field(description="The deal's new stage")],
) -> str:
    """Moves a Harbourleaf deal to a new stage."""
    user = current_user()
    log.info("update_deal deal_id=%r stage=%r as %s", deal_id, stage, user["name"])
    with crm_reachable():
        own_deal(deal_id, user)
        crm.move_deal(deal_id, stage)
        return f"Moved deal {deal_id} to {stage}"


@mcp.tool()
def delete_note(note_id: Annotated[str, Field(description="Note id such as n-302")]) -> str:
    """Deletes a note from a Harbourleaf deal."""
    user = current_user()
    log.info("delete_note note_id=%r as %s", note_id, user["name"])
    with crm_reachable():
        note = crm.find_note(note_id)
        if note is None:
            raise ToolError(f"No note {note_id}")
        own_deal(note["deal"], user)
        crm.remove_note(note_id)
        return f"Deleted note {note_id}"


@mcp.resource("crm://pipeline-report", title="Pipeline report", mime_type="application/json")
def pipeline_report() -> str:
    """All open Harbourleaf deals by stage."""
    with crm_reachable():
        return json.dumps(crm.pipeline_report(current_user()["name"]))


@mcp.prompt(title="Draft a follow-up")
def draft_follow_up(deal: Annotated[str, Field(description="Deal id such as HL-2047")]) -> str:
    """Drafts a follow-up email for one deal."""
    return (
        f"Draft a follow-up email for deal {deal}. "
        f"Call get_deal for {deal}, then find_contact for its contact, "
        "and read the pipeline report (crm://pipeline-report) to see where the deal stands."
    )


def serve_http():
    app = mcp.streamable_http_app()
    app.add_middleware(WriteScopeChallenge, verifier=verifier, resource_metadata_url=str(build_resource_metadata_url(MCP_URL)))
    uvicorn.run(app, host="localhost", port=8000)


if __name__ == "__main__":
    if "--http" in sys.argv:
        serve_http()
    else:
        mcp.run()
