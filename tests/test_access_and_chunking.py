from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ska.chunking import chunk_corpus
from ska.config import settings
from ska.constants import NOT_FOUND_SECTION
from ska.index_store import KnowledgeIndex
from ska.knowledge import get_document_section, list_sources, search


@pytest.fixture(scope="module")
def corpus_chunks():
    return chunk_corpus(settings.ska_corpus_dir)


def test_leave_policy_only_v2_indexed(corpus_chunks):
    leave_chunks = [c for c in corpus_chunks if c.doc_id == "hr-leave-policy"]
    texts = " ".join(c.text for c in leave_chunks)
    assert "24 days" in texts
    assert "20 days" not in texts


def test_finance_cannot_fetch_hr_section():
    payload = get_document_section("finance", "hr-salary-bands", "band-structure")
    assert payload["found"] is False
    assert payload["message"] == NOT_FOUND_SECTION


def test_finance_search_salary_bands_empty():
    hits = search("finance", "salary bands")
    assert hits == []


def test_list_sources_counts(corpus_chunks):
    # counts derived from corpus metadata
    _ = corpus_chunks
    assert len(list_sources("general")) == 5
    assert len(list_sources("finance")) == 8
    assert len(list_sources("hr")) == 8


def test_api_auth():
    from ska.api.app import app

    client = TestClient(app)
    assert client.post("/ask", json={"question": "x"}).status_code == 401
    assert (
        client.post("/ask", json={"question": "x"}, headers={"X-API-Key": "nope"}).status_code
        == 401
    )