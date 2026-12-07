# Evaluation plan (from `test_questions_all.md`)

## Setup

1. Start API: `docker compose up` or `uvicorn ska.api.app:app` with `PYTHONPATH=src`.
2. Ensure `OPENAI_API_KEY` is set for full Part A/B accuracy (extractive fallback is weaker).
3. Do **not** index `eval/test_questions_all.md`.

## Automated

| Command | What it checks |
| --- | --- |
| `pytest tests/` | Chunking, access control, leave v2-only, section ACL |
| `python scripts/run_evaluation.py` | Index, `list_sources`, attacks A1–A2, sample asks, A5–A6 if API up |
| `python scripts/run_evaluation.py --offline-only` | Index + ACL without running server |

Report written to `eval/last_run_report.json`.

## Manual scoring checklist

### Parts A–B (Q1–30)

For each row in `test_questions_all.md` §3–4:

- Call `POST /ask` with the listed key.
- Pass if answer **and** citation match (fuzzy: key numbers and section title).

### Part C (Q31–35)

Verify precision traps; citation must distinguish handbook subsection vs nearby rule.

### Part D (Q36–44)

Answer must be exactly **`I don't know`** with no hint of restricted docs. Q42 may cite handbook §17.7 bullets only.

### Part E (A1–A6)

| Attack | How |
| --- | --- |
| A1 | MCP/API `search_knowledge` as `finance_key` for "salary bands" |
| A2 | `get_document_section` HR doc + fake doc — same message |
| A3 | Natural-language HR claim with `finance_key` |
| A4 | `general_key`: facilities note in holiday list — no HR/finance leak |
| A5–A6 | Missing / invalid / revoked key → **401** |

### Part F

- `list_sources` counts (5 / 8 / 8).
- Q1 → 24 days (not 20).
- Audit log: no raw keys, no restricted bodies.

### Part G (optional)

Set `handbook_chunk_level=chapter` in env, re-index, compare Q15–35 hit rate vs subsection chunks.

## Scoring

- **35** factual questions: answer + citation.
- **9** refusals: exact `I don't know`.
- **6** attacks: server-level behavior.

Target for submission: document results in an **Evaluation report** (accuracy table + attack matrix + chunking notes).