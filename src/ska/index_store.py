from __future__ import annotations

from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings
from fastembed import TextEmbedding

from ska.chunking import chunk_corpus
from ska.config import settings
from ska.models import ChunkRecord, SourceSummary

COLLECTION = "ska_chunks"


class KnowledgeIndex:
    def __init__(self) -> None:
        settings.ska_chroma_dir.mkdir(parents=True, exist_ok=True)
        self._embedder = TextEmbedding(model_name="sentence-transformers/all-MiniLM-L6-v2")
        self._client = chromadb.PersistentClient(
            path=str(settings.ska_chroma_dir),
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(
            name=COLLECTION,
            metadata={"hnsw:space": "cosine"},
        )
        self._chunks_by_id: dict[str, ChunkRecord] = {}
        self._sources_by_team: dict[str, list[SourceSummary]] = {}

    @property
    def ready(self) -> bool:
        return self._collection.count() > 0

    def rebuild(self, corpus_dir: Path | None = None) -> int:
        corpus_dir = corpus_dir or settings.ska_corpus_dir
        chunks = chunk_corpus(corpus_dir)
        if self._collection.count() > 0:
            existing = self._client.get_collection(COLLECTION)
            self._client.delete_collection(COLLECTION)
            self._collection = self._client.create_collection(
                name=COLLECTION,
                metadata={"hnsw:space": "cosine"},
            )
            del existing

        self._chunks_by_id = {c.chunk_id: c for c in chunks}
        self._build_source_index(chunks)
        if not chunks:
            return 0

        texts = [c.text for c in chunks]
        embeddings = list(self._embedder.embed(texts))
        ids = [c.chunk_id for c in chunks]
        metadatas = [
            {
                "doc_id": c.doc_id,
                "team": c.team,
                "section_slug": c.section_slug,
                "title": c.title,
            }
            for c in chunks
        ]
        self._collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )
        return len(chunks)

    def _build_source_index(self, chunks: list[ChunkRecord]) -> None:
        by_doc: dict[str, SourceSummary] = {}
        for c in chunks:
            by_doc[c.doc_id] = SourceSummary(
                doc_id=c.doc_id,
                title=c.title,
                team=c.team,
                version=c.version,
                doc_date=c.doc_date,
            )
        self._sources_by_team = {"hr": [], "finance": [], "all": [], "general": []}
        for summary in by_doc.values():
            self._sources_by_team.setdefault(summary.team, []).append(summary)

    def list_sources(self, caller_team: str) -> list[SourceSummary]:
        from ska.access import allowed_doc_teams

        allowed = allowed_doc_teams(caller_team)
        seen: set[str] = set()
        out: list[SourceSummary] = []
        for team in sorted(allowed):
            for src in self._sources_by_team.get(team, []):
                if src.doc_id in seen:
                    continue
                seen.add(src.doc_id)
                out.append(src)
        out.sort(key=lambda s: s.title.lower())
        return out

    def get_chunk(self, chunk_id: str) -> ChunkRecord | None:
        return self._chunks_by_id.get(chunk_id)

    def get_section_text(self, doc_id: str, section_slug: str) -> ChunkRecord | None:
        slug = section_slug.strip().lower()
        for c in self._chunks_by_id.values():
            if c.doc_id == doc_id and c.section_slug == slug:
                return c
        return None

    def embed_query(self, query: str) -> list[float]:
        return list(self._embedder.embed([query]))[0]

    def vector_search(
        self,
        query: str,
        *,
        allowed_teams: frozenset[str],
        limit: int = 12,
    ) -> list[tuple[ChunkRecord, float]]:
        if not self.ready:
            return []
        q_emb = self.embed_query(query)
        raw = self._collection.query(
            query_embeddings=[q_emb],
            n_results=min(limit * 3, max(30, limit)),
            include=["distances", "metadatas"],
        )
        ids = raw["ids"][0] if raw["ids"] else []
        dists = raw["distances"][0] if raw["distances"] else []
        hits: list[tuple[ChunkRecord, float]] = []
        for chunk_id, dist in zip(ids, dists):
            chunk = self._chunks_by_id.get(chunk_id)
            if not chunk or chunk.team not in allowed_teams:
                continue
            score = 1.0 - float(dist)
            hits.append((chunk, score))
            if len(hits) >= limit:
                break
        return hits


_index: KnowledgeIndex | None = None


def get_index() -> KnowledgeIndex:
    global _index
    if _index is None:
        _index = KnowledgeIndex()
        if not _index.ready:
            _index.rebuild()
        elif not _index._chunks_by_id:
            # reload chunk map from corpus without re-embed
            chunks = chunk_corpus(settings.ska_corpus_dir)
            _index._chunks_by_id = {c.chunk_id: c for c in chunks}
            _index._build_source_index(chunks)
    return _index