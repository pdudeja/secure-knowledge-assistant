"""MCP server: search_knowledge, get_document_section, list_sources (team from env API key)."""

from __future__ import annotations

import json
import os

from mcp.server.fastmcp import FastMCP

from ska.auth import AuthError, team_for_api_key
from ska.index_store import get_index
from ska.knowledge import get_document_section as _get_document_section
from ska.knowledge import list_sources as _list_sources
from ska.knowledge import search

mcp = FastMCP("secure-knowledge-assistant")


def _team_from_env() -> str:
    key = os.environ.get("SKA_MCP_API_KEY", "").strip()
    return team_for_api_key(key)


@mcp.tool()
def search_knowledge(query: str, limit: int = 5) -> str:
    """Search policy documents visible to the caller's team."""
    team = _team_from_env()
    hits = search(team, query, limit=min(max(limit, 1), 10))
    if not hits:
        return json.dumps({"results": [], "message": "No matching content found."})
    return json.dumps({"results": [h.model_dump() for h in hits]})


@mcp.tool()
def get_document_section(doc_id: str, section_slug: str) -> str:
    """Fetch a single section by document id and section slug."""
    team = _team_from_env()
    payload = _get_document_section(team, doc_id, section_slug)
    return json.dumps(payload)


@mcp.tool()
def list_sources() -> str:
    """List documents the caller's team may access."""
    team = _team_from_env()
    sources = _list_sources(team)
    return json.dumps({"sources": [s.model_dump() for s in sources]})


def main() -> None:
    get_index()
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()