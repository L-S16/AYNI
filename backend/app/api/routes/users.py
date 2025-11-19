import uuid
from datetime import datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import col, delete, func, select

from app import crud
from app.api.deps import (
    CurrentUser,
    SessionDep,
    require_role,
)
from app.core.config import settings
from app.core.security import get_password_hash, verify_password
from app.models import (
    InvitationStatus,
    Item,
    Message,
    UpdatePassword,
    User,
    UserCreate,
    UserInvitation,
    UserInvitationCreate,
    UserInvitationRead,
    UserInvitationsPublic,
    UserPublic,
    UserRegister,
    UserRole,
    UsersPublic,
    UserUpdate,
    UserUpdateMe,
)
from app.utils import generate_new_account_email, send_email, send_invitation_email

router = APIRouter(prefix="/users", tags=["users"])


@router.get(
    "/",
    response_model=UsersPublic,
)
async def read_users(
    session: SessionDep,
    current_user: User = Depends(require_role(UserRole.OWNER, UserRole.MANAGER)),  # noqa: ARG001
    skip: int = 0,
    limit: int = 100,
) -> Any:
    """
    Retrieve users.
    """

    count_statement = select(func.count()).select_from(User)
    result = await session.execute(count_statement)
    count = result.one()[0]

    statement = select(User).offset(skip).limit(limit)
    result = await session.execute(statement)
    users = result.scalars().all()

    return UsersPublic(data=users, count=count)


@router.post(
    "/",
    response_model=UserPublic,
)
async def create_user(
    *,
    session: SessionDep,
    current_user: User = Depends(require_role(UserRole.OWNER)),  # noqa: ARG001
    user_in: UserCreate,
) -> Any:
    """
    Create new user.
    """
    user = await crud.get_user_by_email(session=session, email=user_in.email)
    if user:
        raise HTTPException(
            status_code=400,
            detail="The user with this email already exists in the system.",
        )

    user = await crud.create_user(session=session, user_create=user_in)
    if settings.emails_enabled and user_in.email:
        email_data = generate_new_account_email(
            email_to=user_in.email, username=user_in.email, password=user_in.password
        )
        send_email(
            email_to=user_in.email,
            subject=email_data.subject,
            html_content=email_data.html_content,
        )
    return user


@router.patch("/me", response_model=UserPublic)
async def update_user_me(
    *, session: SessionDep, user_in: UserUpdateMe, current_user: CurrentUser
) -> Any:
    """
    Update own user.
    """

    if user_in.email:
        existing_user = await crud.get_user_by_email(
            session=session, email=user_in.email
        )
        if existing_user and existing_user.id != current_user.id:
            raise HTTPException(
                status_code=409, detail="User with this email already exists"
            )
    user_data = user_in.model_dump(exclude_unset=True)
    current_user.sqlmodel_update(user_data)
    session.add(current_user)
    await session.commit()
    await session.refresh(current_user)
    return current_user


@router.patch("/me/password", response_model=Message)
async def update_password_me(
    *, session: SessionDep, body: UpdatePassword, current_user: CurrentUser
) -> Any:
    """
    Update own password.
    """
    if not verify_password(body.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Incorrect password")
    if body.current_password == body.new_password:
        raise HTTPException(
            status_code=400, detail="New password cannot be the same as the current one"
        )
    hashed_password = get_password_hash(body.new_password)
    current_user.hashed_password = hashed_password
    session.add(current_user)
    await session.commit()
    return Message(message="Password updated successfully")


@router.get("/me", response_model=UserPublic)
def read_user_me(current_user: CurrentUser) -> Any:
    """
    Get current user.
    """
    return current_user


@router.delete("/me", response_model=Message)
async def delete_user_me(session: SessionDep, current_user: CurrentUser) -> Any:
    """
    Delete own user.
    """
    if current_user.is_superuser:
        raise HTTPException(
            status_code=403, detail="Super users are not allowed to delete themselves"
        )
    await session.delete(current_user)
    await session.commit()
    return Message(message="User deleted successfully")


@router.post("/signup", response_model=UserPublic)
async def register_user(session: SessionDep, user_in: UserRegister) -> Any:
    """
    Create new user without the need to be logged in.
    """
    user = await crud.get_user_by_email(session=session, email=user_in.email)
    if user:
        raise HTTPException(
            status_code=400,
            detail="The user with this email already exists in the system",
        )
    user_create = UserCreate.model_validate(user_in)
    user = await crud.create_user(session=session, user_create=user_create)
    return user


@router.post("/invite", response_model=UserInvitationRead)
async def invite_user(
    *,
    session: SessionDep,
    current_user: User = Depends(require_role(UserRole.OWNER)),
    invitation_in: UserInvitationCreate,
) -> Any:
    """
    Invite a user to join the tenant (Owner only).

    Creates an invitation with a unique token and 7-day expiration.
    Sends invitation email with signup link.
    """
    # Validate that role is not OWNER (only owners can create tenants during registration)
    if invitation_in.role == UserRole.OWNER:
        raise HTTPException(
            status_code=400,
            detail="Cannot invite users as OWNER. OWNER role is only for tenant creators.",
        )

    # Check if user with this email already exists in this tenant
    statement = select(User).where(
        User.email == invitation_in.email,
        User.tenant_id == current_user.tenant_id,
    )
    result = await session.execute(statement)
    existing_user = result.scalar_one_or_none()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="User with this email already exists in your organization",
        )

    # Check if there's already a pending invitation for this email
    statement = select(UserInvitation).where(
        UserInvitation.email == invitation_in.email,
        UserInvitation.tenant_id == current_user.tenant_id,
        UserInvitation.status == InvitationStatus.PENDING,
    )
    result = await session.execute(statement)
    existing_invitation = result.scalar_one_or_none()

    if existing_invitation:
        raise HTTPException(
            status_code=409,
            detail="A pending invitation already exists for this email",
        )

    # Create invitation with 7-day expiration
    invitation = UserInvitation(
        email=invitation_in.email,
        role=invitation_in.role,
        tenant_id=current_user.tenant_id,
        invited_by=current_user.id,
        expires_at=datetime.utcnow() + timedelta(days=7),
    )

    session.add(invitation)
    await session.commit()
    await session.refresh(invitation)

    # Queue invitation email for async delivery (non-blocking)
    send_invitation_email(
        to_email=invitation.email,
        inviter_name=current_user.full_name or current_user.email,
        role=invitation.role.value,
        token=invitation.token,
    )

    # Prepare response with inviter email
    invitation_read = UserInvitationRead(
        id=invitation.id,
        email=invitation.email,
        role=invitation.role,
        status=invitation.status,
        invited_by_email=current_user.email,
        expires_at=invitation.expires_at,
        created_at=invitation.created_at,
    )

    return invitation_read


@router.get("/invitations", response_model=UserInvitationsPublic)
async def list_invitations(
    session: SessionDep,
    current_user: User = Depends(require_role(UserRole.OWNER)),
    include_all: bool = False,
    skip: int = 0,
    limit: int = 100,
) -> Any:
    """
    List all invitations for the current tenant (Owner only).

    By default, only shows PENDING and ACCEPTED invitations.
    Use include_all=true to show all statuses including EXPIRED and CANCELLED.
    """
    # Build query for tenant's invitations
    statement = select(UserInvitation).where(
        UserInvitation.tenant_id == current_user.tenant_id
    )

    # Filter by status unless include_all is true
    if not include_all:
        statement = statement.where(
            UserInvitation.status.in_(
                [InvitationStatus.PENDING, InvitationStatus.ACCEPTED]
            )
        )

    # Order by creation date (newest first)
    statement = statement.order_by(UserInvitation.created_at.desc())

    # Get count
    count_statement = (
        select(func.count())
        .select_from(UserInvitation)
        .where(UserInvitation.tenant_id == current_user.tenant_id)
    )
    if not include_all:
        count_statement = count_statement.where(
            UserInvitation.status.in_(
                [InvitationStatus.PENDING, InvitationStatus.ACCEPTED]
            )
        )

    result = await session.execute(count_statement)
    count = result.one()[0]

    # Apply pagination
    statement = statement.offset(skip).limit(limit)
    result = await session.execute(statement)
    invitations = result.scalars().all()

    # Get inviter emails
    inviter_ids = [inv.invited_by for inv in invitations]
    inviter_statement = select(User).where(User.id.in_(inviter_ids))
    inviter_result = await session.execute(inviter_statement)
    inviters = {user.id: user.email for user in inviter_result.scalars().all()}

    # Build response with inviter emails
    invitation_reads = [
        UserInvitationRead(
            id=inv.id,
            email=inv.email,
            role=inv.role,
            status=inv.status,
            invited_by_email=inviters.get(inv.invited_by),
            expires_at=inv.expires_at,
            created_at=inv.created_at,
        )
        for inv in invitations
    ]

    return UserInvitationsPublic(data=invitation_reads, count=count)


@router.delete("/invitations/{invitation_id}")
async def cancel_invitation(
    invitation_id: int,
    session: SessionDep,
    current_user: User = Depends(require_role(UserRole.OWNER)),
) -> Message:
    """
    Cancel a pending invitation (Owner only).

    Can only cancel invitations with PENDING status.
    """
    invitation = await session.get(UserInvitation, invitation_id)

    if not invitation:
        raise HTTPException(status_code=404, detail="Invitation not found")

    # Verify invitation belongs to current user's tenant
    if invitation.tenant_id != current_user.tenant_id:
        raise HTTPException(
            status_code=403,
            detail="Cannot cancel invitation from another organization",
        )

    # Can only cancel pending invitations
    if invitation.status != InvitationStatus.PENDING:
        raise HTTPException(
            status_code=400,
            detail=f"Can only cancel pending invitations (current status: {invitation.status.value})",
        )

    invitation.status = InvitationStatus.CANCELLED
    session.add(invitation)
    await session.commit()

    return Message(message="Invitation cancelled successfully")


@router.post("/invitations/{invitation_id}/resend", response_model=UserInvitationRead)
async def resend_invitation(
    invitation_id: int,
    session: SessionDep,
    current_user: User = Depends(require_role(UserRole.OWNER)),
) -> Any:
    """
    Resend an invitation email and reset expiration (Owner only).

    Can only resend invitations with PENDING status.
    Resets expiration to 7 days from now.
    """
    invitation = await session.get(UserInvitation, invitation_id)

    if not invitation:
        raise HTTPException(status_code=404, detail="Invitation not found")

    # Verify invitation belongs to current user's tenant
    if invitation.tenant_id != current_user.tenant_id:
        raise HTTPException(
            status_code=403,
            detail="Cannot resend invitation from another organization",
        )

    # Can only resend pending invitations
    if invitation.status != InvitationStatus.PENDING:
        raise HTTPException(
            status_code=400,
            detail=f"Can only resend pending invitations (current status: {invitation.status.value})",
        )

    # Reset expiration to 7 days from now
    invitation.expires_at = datetime.utcnow() + timedelta(days=7)
    session.add(invitation)
    await session.commit()
    await session.refresh(invitation)

    # Queue invitation email for async delivery (non-blocking)
    send_invitation_email(
        to_email=invitation.email,
        inviter_name=current_user.full_name or current_user.email,
        role=invitation.role.value,
        token=invitation.token,
    )

    # Prepare response with inviter email
    invitation_read = UserInvitationRead(
        id=invitation.id,
        email=invitation.email,
        role=invitation.role,
        status=invitation.status,
        invited_by_email=current_user.email,
        expires_at=invitation.expires_at,
        created_at=invitation.created_at,
    )

    return invitation_read


@router.get("/{user_id}", response_model=UserPublic)
async def read_user_by_id(
    user_id: uuid.UUID,
    session: SessionDep,
    current_user: User = Depends(require_role(UserRole.OWNER, UserRole.MANAGER)),  # noqa: ARG001
) -> Any:
    """
    Get a specific user by id.

    Requires OWNER or MANAGER role.
    """
    user = await session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch(
    "/{user_id}",
    response_model=UserPublic,
)
async def update_user(
    *,
    session: SessionDep,
    current_user: User = Depends(require_role(UserRole.OWNER)),  # noqa: ARG001
    user_id: uuid.UUID,
    user_in: UserUpdate,
) -> Any:
    """
    Update a user.
    """

    db_user = await session.get(User, user_id)
    if not db_user:
        raise HTTPException(
            status_code=404,
            detail="The user with this id does not exist in the system",
        )
    if user_in.email:
        existing_user = await crud.get_user_by_email(
            session=session, email=user_in.email
        )
        if existing_user and existing_user.id != user_id:
            raise HTTPException(
                status_code=409, detail="User with this email already exists"
            )

    db_user = await crud.update_user(session=session, db_user=db_user, user_in=user_in)
    return db_user


@router.delete("/{user_id}")
async def delete_user(
    user_id: uuid.UUID,
    session: SessionDep,
    current_user: User = Depends(require_role(UserRole.OWNER)),
) -> Message:
    """
    Delete a user.
    """
    user = await session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user == current_user:
        raise HTTPException(
            status_code=403, detail="Super users are not allowed to delete themselves"
        )
    statement = delete(Item).where(col(Item.owner_id) == user_id)
    await session.execute(statement)
    await session.delete(user)
    await session.commit()
    return Message(message="User deleted successfully")


# ============================================================================
# User Invitation Endpoints
# ============================================================================
