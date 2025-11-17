from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.deps import SessionDep, require_role
from app.core.security import get_password_hash
from app.models import (
    User,
    UserPublic,
    UserRole,
)

router = APIRouter(tags=["private"], prefix="/private")


class PrivateUserCreate(BaseModel):
    email: str
    password: str
    full_name: str
    is_verified: bool = False


@router.post("/users/", response_model=UserPublic)
async def create_user(
    user_in: PrivateUserCreate,
    session: SessionDep,
    current_user: User = Depends(require_role(UserRole.OWNER)),  # noqa: ARG001
) -> Any:
    """
    Create a new user.
    """

    user = User(
        email=user_in.email,
        full_name=user_in.full_name,
        hashed_password=get_password_hash(user_in.password),
        is_verified=user_in.is_verified,
    )

    session.add(user)
    await session.commit()
    await session.refresh(user)

    return user
