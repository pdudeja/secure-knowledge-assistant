from pydantic import BaseModel, Field


class ChunkRecord(BaseModel):
    chunk_id: str
    doc_id: str
    title: str
    team: str
    version: str
    doc_date: str
    section_slug: str
    section_title: str
    citation: str
    text: str
    parent_chapter: str | None = None


class SearchHit(BaseModel):
    chunk_id: str
    doc_id: str
    title: str
    section_slug: str
    section_title: str
    citation: str
    excerpt: str
    score: float


class SourceSummary(BaseModel):
    doc_id: str
    title: str
    team: str
    version: str
    doc_date: str


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)


class AskResponse(BaseModel):
    answer: str
    citations: list[str] = Field(default_factory=list)