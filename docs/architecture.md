# Secure Knowledge Assistant — architecture

```mermaid
flowchart TB
  subgraph clients [Clients]
    MCP[MCP client]
    APP[Company apps]
  end

  subgraph server [Server]
    API[FastAPI POST /ask]
    MCPsrv[MCP stdio server]
    AUTH[API key to team mapping]
    AGENT[LangGraph agent]
    RET[Retrieval and rerank]
    IDX[Chroma + FastEmbed]
    AUDIT[Audit log]
  end

  MCP --> MCPsrv
  APP --> API
  API --> AUTH
  MCPsrv --> AUTH
  API --> AGENT
  AGENT --> RET
  MCPsrv --> RET
  RET --> IDX
  AUTH --> RET
  API --> AUDIT
  MCPsrv --> AUDIT
```

## LangGraph flow

```mermaid
flowchart LR
  R[retrieve] --> C{relevant?}
  C -->|yes| A[answer with citations]
  C -->|no| W[rewrite query once]
  W --> R2[retrieve again]
  R2 --> C2{relevant?}
  C2 -->|yes| A
  C2 -->|no| X[refuse: I don't know]
```

Access control is enforced in `search_knowledge`, `get_document_section`, and `list_sources` before any content is returned. Restricted documents use the same `not_found` response as missing IDs.