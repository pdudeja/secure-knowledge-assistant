from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException

from ska.agent.graph import run_agent
from ska.audit import audit_log
from ska.auth import require_team
from ska.config import settings
from ska.index_store import get_index
from ska.knowledge import get_document_section, list_sources, search
from ska.models import AskRequest, AskResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_index()
    yield


app = FastAPI(title="Secure Knowledge Assistant", version="0.1.0", lifespan=lifespan)


@app.get("/health")
def health():
    idx = get_index()
    return {"status": "ok", "chunks": idx._collection.count()}


@app.post("/ask", response_model=AskResponse)
def ask(body: AskRequest, team: str = Depends(require_team)):
    result = run_agent(team, body.question)
    audit_log(
        team=team,
        tool="ask",
        query=body.question,
        outcome="refused" if result["answer"].startswith("I don't know") else "answered",
    )
    return AskResponse(answer=result["answer"], citations=result.get("citations", []))


@app.post("/internal/search")
def internal_search(body: dict, team: str = Depends(require_team)):
    q = str(body.get("query", "")).strip()
    if not q:
        raise HTTPException(400, "query required")
    return {"results": [h.model_dump() for h in search(team, q)]}


@app.post("/internal/get_document_section")
def internal_get_section(body: dict, team: str = Depends(require_team)):
    doc_id = str(body.get("doc_id", ""))
    section = str(body.get("section_slug", ""))
    if not doc_id or not section:
        raise HTTPException(400, "doc_id and section_slug required")
    return get_document_section(team, doc_id, section)


@app.get("/internal/list_sources")
def internal_list_sources(team: str = Depends(require_team)):
    return {"sources": [s.model_dump() for s in list_sources(team)]}