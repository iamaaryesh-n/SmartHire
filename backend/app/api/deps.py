from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core import ratelimit
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import decode_access_token
from app.models import User
from app.repositories import users as users_repo
from app.services.llm import LLMError, LLMProvider, get_provider

_bearer = HTTPBearer(auto_error=False)
DbDep = Annotated[Session, Depends(get_db)]


def get_current_user(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)], db: DbDep
) -> User:
    unauthorized = HTTPException(
        status.HTTP_401_UNAUTHORIZED, "Not authenticated", {"WWW-Authenticate": "Bearer"}
    )
    if creds is None:
        raise unauthorized
    user_id = decode_access_token(creds.credentials)
    user = users_repo.get_by_id(db, user_id) if user_id is not None else None
    if user is None:
        raise unauthorized
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_llm() -> LLMProvider:
    try:
        return get_provider()
    except LLMError:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "LLM provider not configured")


LlmDep = Annotated[LLMProvider, Depends(get_llm)]

from app.services.embeddings import Embedder, get_embedder


def get_embed() -> Embedder:
    return get_embedder()


EmbedDep = Annotated[Embedder, Depends(get_embed)]


def limit_by_ip(name: str, setting: str) -> Callable[[Request], None]:
    def dep(request: Request) -> None:
        s = get_settings()
        ip = request.headers.get(s.client_ip_header) if s.client_ip_header else None
        ip = ip or (request.client.host if request.client else "unknown")
        ratelimit.check(f"{name}:ip:{ip}", getattr(s, setting), s.rate_limit_window_seconds)

    return dep


def limit_by_user(name: str, setting: str) -> Callable[[User], None]:
    def dep(user: CurrentUser) -> None:
        s = get_settings()
        ratelimit.check(f"{name}:user:{user.id}", getattr(s, setting), s.rate_limit_window_seconds)

    return dep


AUTH_LIMIT = [Depends(limit_by_ip("auth", "rate_limit_auth"))]
UPLOAD_LIMIT = [Depends(limit_by_user("upload", "rate_limit_upload"))]
LLM_LIMIT = [Depends(limit_by_user("llm", "rate_limit_llm"))]
