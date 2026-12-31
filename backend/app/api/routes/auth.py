from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy.exc import IntegrityError

from app.api.deps import AUTH_LIMIT, CurrentUser, DbDep
from app.core.config import get_settings
from app.core.security import DUMMY_HASH, create_access_token, hash_password, verify_password
from app.repositories import resumes as resumes_repo
from app.repositories import users as users_repo
from app.schemas.auth import LoginIn, RegisterIn, TokenOut, UserOut
from app.services import storage

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED, dependencies=AUTH_LIMIT)
def register(body: RegisterIn, db: DbDep) -> UserOut:
    if not get_settings().allow_registration:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Registration is closed")
    email = body.email.lower()
    if users_repo.get_by_email(db, email):
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    try:
        user = users_repo.create(db, email, hash_password(body.password))
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    return UserOut.model_validate(user)


@router.post("/login", response_model=TokenOut, dependencies=AUTH_LIMIT)
def login(body: LoginIn, db: DbDep) -> TokenOut:
    user = users_repo.get_by_email(db, body.email.lower())
    ok = verify_password(body.password, user.password_hash if user else DUMMY_HASH)
    if user is None or not ok:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")
    return TokenOut(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_data(user: CurrentUser, db: DbDep) -> Response:
    names = resumes_repo.stored_names_for_owner(db, user.id)
    users_repo.delete(db, user)
    storage.delete_files(names)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
