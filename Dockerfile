FROM python:3.12-slim-bookworm

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY src ./src
COPY data/sample_docs ./data/sample_docs

ENV PYTHONPATH=/app/src
ENV SKA_CORPUS_DIR=/app/data/sample_docs
ENV SKA_CHROMA_DIR=/app/data/chroma
ENV SKA_AUDIT_LOG=/app/data/audit.log

RUN pip install --no-cache-dir .

EXPOSE 8000

CMD ["sh", "-c", "python -c 'from ska.index_store import get_index; get_index()' && uvicorn ska.api.app:app --host 0.0.0.0 --port 8000"]