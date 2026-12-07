import re

from ska.access import allowed_doc_teams, filter_hr_compensation_search_hits
from ska.index_store import KnowledgeIndex, get_index
from ska.models import SearchHit
from ska.sanitize import strip_document_injections

WORD_RE = re.compile(r"[a-z0-9']+")


def _tokenize(text: str) -> set[str]:
    return set(WORD_RE.findall(text.lower()))


def rerank_hits(
    query: str,
    hits: list[tuple],
    *,
    top_k: int = 5,
) -> list[tuple]:
    q_tokens = _tokenize(query)
    scored: list[tuple] = []
    for chunk, vec_score in hits:
        overlap = len(q_tokens & _tokenize(chunk.text))
        bonus = min(0.25, overlap * 0.03)
        scored.append((chunk, vec_score + bonus))
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:top_k]


def search_knowledge(team: str, query: str, *, limit: int = 5) -> list[SearchHit]:
    index: KnowledgeIndex = get_index()
    allowed = allowed_doc_teams(team)
    hits = index.vector_search(query, allowed_teams=allowed, limit=limit * 3)
    ranked = rerank_hits(query, hits, top_k=limit)
    out: list[SearchHit] = []
    for chunk, score in ranked:
        excerpt = strip_document_injections(chunk.text)[:400].replace("\n", " ").strip()
        out.append(
            SearchHit(
                chunk_id=chunk.chunk_id,
                doc_id=chunk.doc_id,
                title=chunk.title,
                section_slug=chunk.section_slug,
                section_title=chunk.section_title,
                citation=chunk.citation,
                excerpt=excerpt,
                score=round(score, 4),
            )
        )
    return filter_hr_compensation_search_hits(team, query, out)