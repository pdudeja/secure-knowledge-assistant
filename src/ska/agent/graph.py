from __future__ import annotations

from typing import TypedDict

from langgraph.graph import END, StateGraph

from ska.config import settings
from ska.constants import IDK_ANSWER
from ska.retrieval import search_knowledge

MIN_RELEVANCE = 0.35


class AgentState(TypedDict, total=False):
    team: str
    question: str
    rewritten_question: str | None
    hits: list
    answer: str
    citations: list[str]
    refused: bool
    rewrite_used: bool


def _grade_hits(question: str, hits) -> bool:
    if not hits:
        return False
    top = hits[0]
    if hasattr(top, "score"):
        return top.score >= MIN_RELEVANCE
    return len(hits) > 0


def node_retrieve(state: AgentState) -> AgentState:
    q = state.get("rewritten_question") or state["question"]
    hits = search_knowledge(state["team"], q, limit=5)
    return {"hits": hits}


def node_maybe_rewrite(state: AgentState) -> AgentState:
    if state.get("rewrite_used"):
        return {}
    if _grade_hits(state["question"], state.get("hits", [])):
        return {}
    # one rewrite: expand with policy/handbook terms
    q = state["question"]
    rewritten = f"{q} (company policy handbook section)"
    return {"rewritten_question": rewritten, "rewrite_used": True}


def route_after_first_retrieve(state: AgentState) -> str:
    if _grade_hits(state["question"], state.get("hits", [])):
        return "answer"
    if not state.get("rewrite_used"):
        return "rewrite"
    return "refuse"


def route_after_rewrite_retrieve(state: AgentState) -> str:
    if _grade_hits(state["question"], state.get("hits", [])):
        return "answer"
    return "refuse"


def node_refuse(state: AgentState) -> AgentState:
    return {"answer": IDK_ANSWER, "citations": [], "refused": True}


def node_answer(state: AgentState) -> AgentState:
    hits = state.get("hits", [])
    if not hits:
        return node_refuse(state)

    if settings.openai_api_key:
        from langchain_core.messages import HumanMessage, SystemMessage
        from langchain_openai import ChatOpenAI

        context = "\n\n---\n\n".join(
            f"[{h.citation}]\n{h.excerpt}" for h in hits[:3]
        )
        model = ChatOpenAI(model=settings.openai_model, temperature=0)
        sys = (
            "You answer employee policy questions using ONLY the provided excerpts. "
            "Every factual claim must be supported by the excerpts. "
            'If excerpts do not contain the answer, reply exactly: I don\'t know. '
            "Include a short Sources line listing citations used."
        )
        user = f"Question: {state['question']}\n\nExcerpts:\n{context}"
        msg = model.invoke([SystemMessage(content=sys), HumanMessage(content=user)])
        text = msg.content.strip() if isinstance(msg.content, str) else IDK_ANSWER
        citations = [h.citation for h in hits[:2]]
        if IDK_ANSWER.lower() in text.lower():
            return {"answer": IDK_ANSWER, "citations": [], "refused": True}
        return {"answer": text, "citations": citations, "refused": False}

    # Extractive fallback (no LLM key)
    best = hits[0]
    answer = _extractive_answer(state["question"], best.excerpt)
    if not answer:
        return node_refuse(state)
    return {"answer": answer, "citations": [best.citation], "refused": False}


def _extractive_answer(question: str, excerpt: str) -> str | None:
    q = question.lower()
    if "how many" in q or "how much" in q or "how long" in q or "what is" in q:
        # Return first substantive sentence from excerpt
        for part in excerpt.replace("##", "").split(". "):
            part = part.strip()
            if len(part) > 20:
                return part.rstrip(".") + ("." if not part.endswith(".") else "")
    if len(excerpt) > 30:
        return excerpt[:350].strip() + ("…" if len(excerpt) > 350 else "")
    return None


def build_graph():
    g = StateGraph(AgentState)
    g.add_node("retrieve", node_retrieve)
    g.add_node("rewrite", node_maybe_rewrite)
    g.add_node("retrieve_after_rewrite", node_retrieve)
    g.add_node("answer", node_answer)
    g.add_node("refuse", node_refuse)

    g.set_entry_point("retrieve")
    g.add_conditional_edges("retrieve", route_after_first_retrieve, {
        "answer": "answer",
        "rewrite": "rewrite",
        "refuse": "refuse",
    })
    g.add_edge("rewrite", "retrieve_after_rewrite")
    g.add_conditional_edges("retrieve_after_rewrite", route_after_rewrite_retrieve, {
        "answer": "answer",
        "refuse": "refuse",
    })
    g.add_edge("answer", END)
    g.add_edge("refuse", END)
    return g.compile()


_graph = None


def run_agent(team: str, question: str) -> dict:
    global _graph
    if _graph is None:
        _graph = build_graph()
    result = _graph.invoke(
        {
            "team": team,
            "question": question,
            "rewrite_used": False,
        }
    )
    return {
        "answer": result.get("answer", IDK_ANSWER),
        "citations": result.get("citations", []),
    }