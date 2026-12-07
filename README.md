# Secure Knowledge Assistant (C2)

Team-scoped policy Q&A with citations, MCP tools, LangGraph routing, and Docker.

## Quick start

```bash
cd secure-knowledge-assistant
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
# optional: set OPENAI_API_KEY for higher-quality answers
uvicorn ska.api.app:app --reload --app-dir src --host 0.0.0.0 --port 8000
```

Docker:

```bash
docker compose up --build
```

## API keys (assessment)

| Key | Team | Visible docs |
| --- | --- | --- |
| `hr_key` | hr | HR + `all` |
| `finance_key` | finance | Finance + `all` |
| `general_key` | general | `all` only |

Send `X-API-Key` on every request. Team is derived **only** from the key.

```bash
curl -s -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -H "X-API-Key: hr_key" \
  -d '{"question":"How many days of annual leave do employees get?"}'
```

## MCP

Set `SKA_MCP_API_KEY` to one of the keys above, then run:

```bash
export SKA_MCP_API_KEY=finance_key
export PYTHONPATH=src
python -m ska.mcp_server
```

Tools: `search_knowledge`, `get_document_section`, `list_sources`.

## Indexing

On first start the API builds a Chroma index from `data/sample_docs` (superseded leave v1 is skipped). Handbook chunks use `###` subsections by default (`SKA_HANDBOOK_CHUNK_LEVEL` via `handbook_chunk_level` in settings).

Rebuild manually:

```bash
PYTHONPATH=src python scripts/index_corpus.py
```

## Evaluation

See `eval/EVALUATION_PLAN.md`. Run the automated smoke suite (retrieval + access control):

```bash
PYTHONPATH=src pytest tests/
PYTHONPATH=src python scripts/run_evaluation.py --base-url http://localhost:8000
```

## Deliverables map

| Requirement | Location |
| --- | --- |
| Retrieval + rerank | `src/ska/index_store.py`, `retrieval.py` |
| MCP | `src/ska/mcp_server.py` |
| LangGraph agent | `src/ska/agent/graph.py` |
| POST /ask | `src/ska/api/app.py` |
| Access control | `src/ska/access.py`, `knowledge.py` |
| Audit log | `src/ska/audit.py` |
| Docker | `Dockerfile`, `docker-compose.yml` |
| Diagram | `docs/architecture.md` |

## run mcp on local
npx @modelcontextprotocol/inspector \
  -e PYTHONPATH=src \
  -e SKA_MCP_API_KEY=hr_key \
  .venv/bin/python -m ska.mcp_server