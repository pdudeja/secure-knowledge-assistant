from fastapi import Header, HTTPException

from ska.config import settings

API_KEY_HEADER = "X-API-Key"


class AuthError(Exception):
    pass


def team_for_api_key(api_key: str | None) -> str:
    if not api_key or not api_key.strip():
        raise AuthError("API key required")
    key = api_key.strip()
    if key in settings.revoked_key_set():
        raise AuthError("Invalid API key")
    team = settings.key_to_team().get(key)
    if not team:
        raise AuthError("Invalid API key")
    return team


def resolve_team(api_key: str | None) -> str:
    try:
        return team_for_api_key(api_key)
    except AuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


async def require_team(x_api_key: str | None = Header(default=None, alias="X-API-Key")) -> str:
    return resolve_team(x_api_key)