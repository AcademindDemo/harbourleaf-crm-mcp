import json
import logging
from contextlib import contextmanager
from typing import Annotated, Literal

from pydantic import Field

import crm
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

mcp = MCPServer("harbourleaf-crm", version="1.0.0")
log = logging.getLogger(__name__)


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
    log.info("find_contact query=%r limit=%r", query, limit)
    with crm_reachable():
        return json.dumps(crm.search_contacts(query, limit))


@mcp.tool()
def get_deal(deal_id: Annotated[str, Field(description="Deal id such as HL-2047")]) -> str:
    """Gets a Harbourleaf deal with its notes."""
    log.info("get_deal deal_id=%r", deal_id)
    with crm_reachable():
        deal = crm.find_deal(deal_id)
        if deal is None:
            raise ToolError(f"No deal {deal_id}")
        return json.dumps({**deal, "notes": crm.deal_notes(deal_id)})


@mcp.tool()
def update_deal(
    deal_id: Annotated[str, Field(description="Deal id such as HL-2047")],
    stage: Annotated[Literal["Lead", "Proposal", "Negotiation", "Won", "Lost"], Field(description="The deal's new stage")],
) -> str:
    """Moves a Harbourleaf deal to a new stage."""
    log.info("update_deal deal_id=%r stage=%r", deal_id, stage)
    with crm_reachable():
        if crm.find_deal(deal_id) is None:
            raise ToolError(f"No deal {deal_id}")
        crm.move_deal(deal_id, stage)
        return f"Moved deal {deal_id} to {stage}"


@mcp.tool()
def delete_note(note_id: Annotated[str, Field(description="Note id such as n-302")]) -> str:
    """Deletes a note from a Harbourleaf deal."""
    log.info("delete_note note_id=%r", note_id)
    with crm_reachable():
        if crm.find_note(note_id) is None:
            raise ToolError(f"No note {note_id}")
        crm.remove_note(note_id)
        return f"Deleted note {note_id}"


@mcp.resource("crm://pipeline-report", title="Pipeline report", mime_type="application/json")
def pipeline_report() -> str:
    """All open Harbourleaf deals by stage."""
    return json.dumps(crm.pipeline_report())


@mcp.prompt(title="Draft a follow-up")
def draft_follow_up(deal: Annotated[str, Field(description="Deal id such as HL-2047")]) -> str:
    """Drafts a follow-up email for one deal."""
    return (
        f"Draft a follow-up email for deal {deal}. "
        f"Call get_deal for {deal}, then find_contact for its contact, "
        "and read the pipeline report (crm://pipeline-report) to see where the deal stands."
    )


if __name__ == "__main__":
    mcp.run()
