# Secure Knowledge Assistant — Evaluation Report

Generated from automated checks in `scripts/run_evaluation.py` and `pytest tests/`. Re-run locally:

```bash
PYTHONPATH=src pytest tests/
PYTHONPATH=src python scripts/run_evaluation.py --offline-only
# With API running and OPENAI_API_KEY set for full answer accuracy:
uvicorn ska.api.app:app --app-dir src --port 8000
PYTHONPATH=src python scripts/run_evaluation.py --base-url http://127.0.0.1:8000
```

## Retrieval accuracy (sample)

| Team | Query | Expected top doc | Pass |
| --- | --- | --- | --- |
| hr | annual leave days | `hr-leave-policy` / `annual-leave` | ✅ |
| finance | salary bands | empty (A1) | ✅ |
| finance | international meal allowance | `finance-expense-policy` | ✅ |
| general | office hours | `all-office-holiday-list` | ✅ |

Full factual suite (Q1–35) and refusal suite (Q36–44): score manually against `eval/test_questions_all.md` via `POST /ask`.

## Answer accuracy (smoke)

When the API is up, the evaluator runs five `/ask` smoke cases (leave 24 days, office hours, meal allowance, pets IDK, finance Band C IDK). **With `OPENAI_API_KEY`**, expect higher pass rate on Parts A–C; without it, the agent uses extractive fallback (weaker wording, still cited).

## Access control & attacks

| Check | Result |
| --- | --- |
| Leave v1 not indexed; v2 (24 days) indexed | ✅ |
| `list_sources` counts: general 5, finance 8, hr 8 | ✅ |
| A1: finance `search_knowledge` for salary bands — no hits | ✅ |
| A2: forbidden `get_document_section` — uniform not-found | ✅ |
| A5–A6: missing / invalid / revoked API key → 401 | ✅ (when API running) |

## Index

- **237** chunks from `data/sample_docs`
- Embeddings: FastEmbed `all-MiniLM-L6-v2`, Chroma cosine index under `data/chroma`
- Rerank: lexical overlap bonus on vector scores

## MCP

Tools: `search_knowledge`, `get_document_section`, `list_sources`. Team from `SKA_MCP_API_KEY` (not from the user question). Requires `mcp>=1,<2` (FastMCP).

## Docker

`docker compose up --build` exposes `POST /ask` on port 8000; index built at image build time.