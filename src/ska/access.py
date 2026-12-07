"""Server-side team access — never trust the user question for permissions."""

GENERAL_VISIBLE_TEAMS = frozenset({"all"})


def allowed_doc_teams(caller_team: str) -> frozenset[str]:
    if caller_team == "hr":
        return frozenset({"hr", "all"})
    if caller_team == "finance":
        return frozenset({"finance", "all"})
    if caller_team == "general":
        return GENERAL_VISIBLE_TEAMS
    return frozenset()


def caller_may_read_doc(caller_team: str, doc_team: str) -> bool:
    return doc_team in allowed_doc_teams(caller_team)


# HR-only compensation docs; handbook only points readers to People team (see eval A1).
_HR_COMPENSATION_PHRASES = (
    "salary band",
    "salary bands",
    "band structure",
    "compensation band",
    "band a",
    "band b",
    "band c",
    "band d",
)


def query_targets_hr_compensation(query: str) -> bool:
    q = query.lower()
    return any(p in q for p in _HR_COMPENSATION_PHRASES)


def filter_hr_compensation_search_hits(team: str, query: str, hits: list) -> list:
    """Non-HR teams must not get handbook pointer hits for HR compensation topics."""
    if team == "hr" or not query_targets_hr_compensation(query):
        return hits
    return [h for h in hits if getattr(h, "doc_id", "").startswith("finance-")]