import enum
import uuid
from datetime import datetime

import sqlalchemy.dialects.postgresql
from pydantic import EmailStr
from sqlmodel import Column, Enum, Field, Relationship, SQLModel

# ============================================================================
# Multi-Tenant Core Models
# ============================================================================


class Tenant(SQLModel, table=True):
    """Root tenant table for multi-tenancy isolation via RLS"""

    __tablename__ = "tenants"

    id: int | None = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    users: list["User"] = Relationship(back_populates="tenant", cascade_delete=True)
    companies: list["Company"] = Relationship(
        back_populates="tenant", cascade_delete=True
    )
    invitations: list["UserInvitation"] = Relationship(cascade_delete=True)


class Company(SQLModel, table=True):
    """Company table with tenant isolation"""

    __tablename__ = "companies"

    id: int | None = Field(default=None, primary_key=True)
    tenant_id: int = Field(foreign_key="tenants.id", nullable=False, index=True)
    name: str = Field(max_length=255, nullable=False)
    identifier: str | None = Field(
        default=None, max_length=50, unique=True, index=True
    )  # RUT for Chile, tax ID - MUST be unique across all companies
    country: str = Field(max_length=50, nullable=False)
    industry: str | None = Field(default=None, max_length=100)
    timezone: str = Field(default="America/Santiago", max_length=50)
    currency: str = Field(default="CLP", max_length=3)  # Story 3.5
    fiscal_year_start: int = Field(default=1, ge=1, le=12)  # Story 3.5
    opt_in_benchmarking: bool = Field(default=True)
    is_demo: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    deleted_at: datetime | None = Field(
        default=None, index=True
    )  # Story 3.7: Soft delete

    # Relationships
    tenant: Tenant | None = Relationship(back_populates="companies")
    locations: list["Location"] = Relationship(
        back_populates="company", cascade_delete=True
    )


class Location(SQLModel, table=True):
    """Location table with tenant-scoped access via company"""

    __tablename__ = "locations"

    id: int | None = Field(default=None, primary_key=True)
    company_id: int = Field(foreign_key="companies.id", nullable=False, index=True)
    name: str = Field(max_length=255, nullable=False)
    address: str | None = Field(default=None)
    website: str | None = Field(default=None, max_length=255)
    is_primary: bool = Field(default=False)
    deleted_at: datetime | None = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    company: Company | None = Relationship(back_populates="locations")


# ============================================================================
# User-Company Junction Table (Story 3.4 - Multi-Company Support)
# ============================================================================


class UserCompany(SQLModel, table=True):
    """
    Junction table linking users to companies with role-based access.

    Enables multi-company support where one user can access multiple companies.
    User.tenant_id represents the CURRENTLY SELECTED company's tenant.
    This table tracks ALL companies a user has access to.

    Story 3.4: Company Switcher for Multi-Company Users
    """

    __tablename__ = "user_companies"

    id: int | None = Field(default=None, primary_key=True)
    user_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE", index=True
    )
    company_id: int = Field(
        foreign_key="companies.id", nullable=False, ondelete="CASCADE", index=True
    )
    role: str = Field(
        max_length=20,
        nullable=False,
        description="User role for this company: owner, manager, analyst, viewer",
    )
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        """SQLModel config for unique constraint"""

        table_args = {"unique_together": ("user_id", "company_id")}


# ============================================================================
# CSV Upload & Column Mapping Models (Epic 4)
# ============================================================================


class MappingTemplate(SQLModel, table=True):
    """
    Saved column mapping templates for CSV uploads.

    Allows users to save their column mappings for reuse across multiple uploads.
    Particularly useful for regular uploads from the same POS system.

    Story 4.2: Column Mapping Interface with Chilean POS Intelligence
    """

    __tablename__ = "mapping_templates"

    id: int | None = Field(default=None, primary_key=True)
    company_id: int = Field(
        foreign_key="companies.id", nullable=False, ondelete="CASCADE", index=True
    )
    location_id: int | None = Field(
        default=None, foreign_key="locations.id", ondelete="SET NULL"
    )
    name: str = Field(max_length=255, nullable=False)
    mapping_config: dict = Field(
        sa_column=Column(
            "mapping_config", type_=sqlalchemy.dialects.postgresql.JSONB, nullable=False
        ),
        description="Column mappings: {csv_column -> system_column}",
    )
    format_config: dict = Field(
        sa_column=Column(
            "format_config", type_=sqlalchemy.dialects.postgresql.JSONB, nullable=False
        ),
        description="Format settings: number_format, date_format, detected_pos_system",
    )
    detected_pos_system: str | None = Field(
        default=None,
        max_length=100,
        description="Detected POS: defontana, buk, nubox, siigo, or generic",
    )
    is_default: bool = Field(
        default=False, description="Default template for this location"
    )
    last_used_at: datetime | None = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# Transaction Models (Story 3.2 - Demo Data)
# ============================================================================


class Transaction(SQLModel, table=True):
    """
    Transaction model for storing raw transaction data.

    Part of Epic 4 (CSV uploads) but minimal version added in Story 3.2
    for demo company synthetic data generation.
    """

    id: int | None = Field(default=None, primary_key=True)
    company_id: int = Field(foreign_key="companies.id", index=True)
    location_id: int = Field(foreign_key="locations.id", index=True)

    # Transaction details
    transaction_datetime: datetime = Field(index=True)
    transaction_id: str = Field(max_length=100, index=True)
    product_id: str = Field(max_length=100)
    quantity: float
    price_total: float
    cost_total: float | None = None
    margin: float | None = None
    customer_id: str | None = Field(default=None, max_length=100)
    category: str | None = Field(default=None, max_length=100)

    created_at: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# User Models (Extended for Multi-Tenancy)
# ============================================================================


class UserRole(str, enum.Enum):
    """User role enumeration for RBAC"""

    OWNER = "owner"
    MANAGER = "manager"
    ANALYST = "analyst"
    VIEWER = "viewer"


# Shared properties
class UserBase(SQLModel):
    email: EmailStr = Field(unique=True, index=True, max_length=255)
    is_active: bool = True
    is_superuser: bool = False
    full_name: str | None = Field(default=None, max_length=255)


# Properties to receive via API on creation
class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=128)


class UserRegister(SQLModel):
    email: EmailStr = Field(max_length=255)
    password: str = Field(
        min_length=8,
        max_length=128,
        description="Password must be at least 8 characters long",
    )
    full_name: str | None = Field(default=None, max_length=255)


# Properties to receive via API on update, all are optional
class UserUpdate(UserBase):
    email: EmailStr | None = Field(default=None, max_length=255)  # type: ignore
    password: str | None = Field(default=None, min_length=8, max_length=128)


class UserUpdateMe(SQLModel):
    full_name: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = Field(default=None, max_length=255)


class UpdatePassword(SQLModel):
    current_password: str = Field(min_length=8, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


# Database model, database table inferred from class name
# Compatible with fastapi-users for authentication
class User(UserBase, table=True):
    """User model with multi-tenant support and fastapi-users integration"""

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    hashed_password: str | None = Field(
        default=None, description="Password hash (null for OAuth-only users)"
    )  # Story 2.5: nullable for OAuth users
    is_verified: bool = Field(
        default=False, description="Email verification status"
    )  # fastapi-users uses is_verified instead of email_verified
    demo_created: bool = Field(
        default=False, description="Has user created demo company"
    )  # Story 3.2: Track demo company creation for first-login flow

    # Multi-tenant and custom fields
    tenant_id: int | None = Field(default=None, foreign_key="tenants.id", index=True)
    role: UserRole = Field(
        sa_column=Column(
            Enum(UserRole, values_callable=lambda x: [e.value for e in x]),
            nullable=False,
            server_default="viewer",
        ),
        default=UserRole.VIEWER,
        description="User role for RBAC",
    )
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    tenant: Tenant | None = Relationship(back_populates="users")
    items: list["Item"] = Relationship(back_populates="owner", cascade_delete=True)
    refresh_tokens: list["RefreshToken"] = Relationship(
        back_populates="user", cascade_delete=True
    )
    oauth_accounts: list["OAuthAccount"] = Relationship(
        back_populates="user", cascade_delete=True
    )
    sent_invitations: list["UserInvitation"] = Relationship(
        sa_relationship_kwargs={"foreign_keys": "UserInvitation.invited_by"},
        cascade_delete=True,
    )


# RefreshToken model for secure token storage and rotation
class RefreshToken(SQLModel, table=True):
    """Refresh token model for JWT token rotation and session persistence"""

    __tablename__ = "refresh_tokens"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    user_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE", index=True
    )
    token_hash: str = Field(max_length=255, nullable=False, index=True)
    expires_at: datetime = Field(nullable=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    used_at: datetime | None = Field(default=None)
    revoked_at: datetime | None = Field(default=None)

    # Relationships
    user: User | None = Relationship(back_populates="refresh_tokens")


# OAuthAccount model for Google OAuth integration (Story 2.5)
class OAuthAccount(SQLModel, table=True):
    """OAuth account model for linking external OAuth providers (e.g., Google) to users"""

    __tablename__ = "oauth_accounts"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    user_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE", index=True
    )
    oauth_name: str = Field(
        max_length=50,
        nullable=False,
        description="OAuth provider name (e.g., 'google')",
    )
    access_token: str = Field(
        nullable=False, description="Encrypted OAuth access token"
    )
    refresh_token: str | None = Field(
        default=None, description="Encrypted OAuth refresh token"
    )
    expires_at: datetime | None = Field(
        default=None, description="Access token expiration time"
    )
    account_id: str = Field(
        max_length=255,
        nullable=False,
        description="OAuth provider user ID (e.g., Google sub)",
    )
    account_email: str = Field(
        max_length=320, nullable=False, description="Email from OAuth provider"
    )
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    user: User | None = Relationship(back_populates="oauth_accounts")


# ============================================================================
# User Invitation Models
# ============================================================================


class InvitationStatus(str, enum.Enum):
    """Invitation status enumeration"""

    PENDING = "pending"
    ACCEPTED = "accepted"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class UserInvitation(SQLModel, table=True):
    """User invitation model for team member onboarding"""

    __tablename__ = "user_invitations"

    id: int | None = Field(default=None, primary_key=True)
    email: EmailStr = Field(max_length=320, nullable=False, index=True)
    token: str = Field(
        max_length=255,
        nullable=False,
        unique=True,
        index=True,
        default_factory=lambda: str(uuid.uuid4()),
    )
    tenant_id: int = Field(foreign_key="tenants.id", nullable=False, index=True)
    role: UserRole = Field(
        sa_column=Column(
            Enum(UserRole, values_callable=lambda x: [e.value for e in x]),
            nullable=False,
        ),
        description="Role to assign to invited user",
    )
    invited_by: uuid.UUID = Field(
        foreign_key="user.id",
        nullable=False,
        description="User who sent the invitation",
    )
    status: InvitationStatus = Field(
        sa_column=Column(
            Enum(InvitationStatus, values_callable=lambda x: [e.value for e in x]),
            nullable=False,
            server_default="pending",
        ),
        default=InvitationStatus.PENDING,
    )
    expires_at: datetime = Field(nullable=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Note: Relationships will be added to Tenant, User models separately


# Invitation schemas
class UserInvitationCreate(SQLModel):
    """Schema for creating a new invitation"""

    email: EmailStr = Field(max_length=320)
    role: UserRole = Field(description="Role to assign (manager, analyst, or viewer)")


class UserInvitationRead(SQLModel):
    """Schema for reading invitation details"""

    id: int
    email: EmailStr
    role: UserRole
    status: InvitationStatus
    invited_by_email: str | None = None
    expires_at: datetime
    created_at: datetime


class UserInvitationsPublic(SQLModel):
    """Schema for list of invitations"""

    data: list[UserInvitationRead]
    count: int


# Properties to return via API, id is always required
class UserPublic(UserBase):
    id: uuid.UUID
    is_verified: bool
    role: UserRole


class UsersPublic(SQLModel):
    data: list[UserPublic]
    count: int


# Shared properties
class ItemBase(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=255)


# Properties to receive on item creation
class ItemCreate(ItemBase):
    pass


# Properties to receive on item update
class ItemUpdate(ItemBase):
    title: str | None = Field(default=None, min_length=1, max_length=255)  # type: ignore


# Database model, database table inferred from class name
class Item(ItemBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    owner_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE"
    )
    owner: User | None = Relationship(back_populates="items")


# Properties to return via API, id is always required
class ItemPublic(ItemBase):
    id: uuid.UUID
    owner_id: uuid.UUID


class ItemsPublic(SQLModel):
    data: list[ItemPublic]
    count: int


# Generic message
class Message(SQLModel):
    message: str


# JSON payload containing access token and optional refresh token
class Token(SQLModel):
    access_token: str
    token_type: str = "bearer"
    refresh_token: str | None = None


# Contents of JWT token
class TokenPayload(SQLModel):
    sub: str | None = None


class NewPassword(SQLModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)


class ResendVerificationRequest(SQLModel):
    email: EmailStr = Field(
        max_length=255, description="Email address to resend verification to"
    )


class PasswordResetRequest(SQLModel):
    """Request model for password reset"""

    email: EmailStr = Field(
        max_length=255, description="Email address to send password reset link to"
    )


class PasswordResetConfirm(SQLModel):
    """Request model for password reset confirmation"""

    token: str = Field(description="Password reset token from email")
    new_password: str = Field(
        min_length=8, description="New password (minimum 8 characters)"
    )
