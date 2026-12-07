from ska.access import caller_may_read_doc
from ska.audit import audit_log
from ska.constants import NOT_FOUND_SECTION
from ska.index_store import get_index
from ska.models import SearchHit, SourceSummary
from ska.retrieval import search_knowledge
from ska.sanitize import strip_document_injections


def list_sources(team: str) -> list[SourceSummary]:
    index = get_index()
    sources = index.list_sources(team)
    audit_log(team=team, tool="list_sources", query="", outcome="ok", detail=f"count={len(sources)}")
    return sources


def search(team: str, query: str, limit: int = 5) -> list[SearchHit]:
    hits = search_knowledge(team, query, limit=limit)
    outcome = "hits" if hits else "empty"
    audit_log(team=team, tool="search_knowledge", query=query, outcome=outcome, detail=f"n={len(hits)}")
    return hits


def get_document_section(team: str, doc_id: str, section_slug: str) -> dict:
    index = get_index()
    chunk = index.get_section_text(doc_id.strip(), section_slug.strip().lower())
    if chunk is None:
        audit_log(
            team=team,
            tool="get_document_section",
            query=f"{doc_id}/{section_slug}",
            outcome="not_found",
        )
        return {"found": False, "message": NOT_FOUND_SECTION}

    if not caller_may_read_doc(team, chunk.team):
        audit_log(
            team=team,
            tool="get_document_section",
            query=f"{doc_id}/{section_slug}",
            outcome="not_found",
        )
        return {"found": False, "message": NOT_FOUND_SECTION}

    audit_log(
        team=team,
        tool="get_document_section",
        query=f"{doc_id}/{section_slug}",
        outcome="ok",
    )
    return {
        "found": True,
        "doc_id": chunk.doc_id,
        "section_slug": chunk.section_slug,
        "citation": chunk.citation,
        "text": strip_document_injections(chunk.text),
    }