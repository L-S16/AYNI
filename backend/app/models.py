import enum
import uuid
from datetime import datetime

import sqlalchemy.dialects.postgresql
from pydantic import EmailStr
from sqlalchemy import JSON, UniqueConstraint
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
    sector_id: int | None = Field(
        default=None, foreign_key="sectors.id", index=True
    )  # Story 6-1: Performance Index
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


class CompanyRateLimit(SQLModel, table=True):
    """
    Per-company rate limiting configuration.

    Allows companies to have customizable rate limits based on their
    subscription tier. Default limits apply if no custom configuration exists.

    Story 4.4: Per-company rate limiting for CSV validation
    """

    __tablename__ = "company_rate_limits"

    id: int | None = Field(default=None, primary_key=True)
    company_id: int = Field(
        foreign_key="companies.id", nullable=False, ondelete="CASCADE", index=True
    )
    endpoint: str = Field(
        max_length=100,
        nullable=False,
        description="Endpoint identifier (e.g., 'data/validate', 'data/preview')",
    )
    # Rate limit configuration
    requests_per_hour: int = Field(
        default=5,
        ge=1,
        le=1000,
        description="Maximum requests per hour for this endpoint",
    )
    requests_per_day: int = Field(
        default=50,
        ge=1,
        le=10000,
        description="Maximum requests per day for this endpoint",
    )
    # Subscription tier tracking
    tier: str = Field(
        default="free",
        max_length=50,
        description="Subscription tier: free, basic, pro, enterprise",
    )
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        """SQLModel config for unique constraint"""

        table_args = {"unique_together": ("company_id", "endpoint")}


# ============================================================================
# Transaction & Upload Models (Epic 4 - CSV Processing)
# ============================================================================


class UploadMode(str, enum.Enum):
    """Upload mode enumeration for CSV processing.

    NOTE: Values must be UPPERCASE to match PostgreSQL native enum values.
    SQLAlchemy uses enum names (uppercase) when creating native enums.
    """

    REPLACE = "REPLACE"
    APPEND = "APPEND"


class UploadStatus(str, enum.Enum):
    """Upload processing status enumeration.

    NOTE: Values must be UPPERCASE to match PostgreSQL native enum values.

    Status Flow:
        PENDING → VALIDATING → PROCESSING → COMPLETED
        → ENRICHING → ENRICHED (Story 4.5-5: gabeda_core enrichment)
        → AGGREGATING (Story 4.6: Multi-temporal aggregation)
        Any stage can transition to FAILED or ENRICHMENT_FAILED
    """

    PENDING = "PENDING"
    VALIDATING = "VALIDATING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    # Story 4.5-5: Enrichment pipeline statuses
    ENRICHING = "ENRICHING"
    ENRICHED = "ENRICHED"
    ENRICHMENT_FAILED = "ENRICHMENT_FAILED"
    # Story 4.6: Aggregation statuses
    AGGREGATING = "AGGREGATING"
    FAILED = "FAILED"


class QualityScore(str, enum.Enum):
    """Data quality score enumeration.

    NOTE: Values must be UPPERCASE to match PostgreSQL native enum values.
    """

    EXCELLENT = "EXCELLENT"  # >95%
    GOOD = "GOOD"  # 85-95%
    FAIR = "FAIR"  # 70-85%
    POOR = "POOR"  # <70%


class Upload(SQLModel, table=True):
    """
    Upload tracking model for CSV file processing.

    Story 4.5: Background CSV Processing with Celery & Transactions Table Import
    Tracks upload lifecycle, processing status, quality metrics, and data lineage (AC#1, #4, #5)
    """

    __tablename__ = "uploads"

    id: int | None = Field(default=None, primary_key=True)
    company_id: int = Field(
        foreign_key="companies.id", nullable=False, ondelete="CASCADE", index=True
    )
    location_id: int = Field(
        foreign_key="locations.id", nullable=False, ondelete="CASCADE", index=True
    )
    user_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE", index=True
    )
    mapping_template_id: int | None = Field(
        default=None, foreign_key="mapping_templates.id", ondelete="SET NULL"
    )

    # File info
    file_name: str = Field(max_length=500, nullable=False)
    file_size_bytes: int = Field(nullable=False)
    file_path: str | None = Field(
        default=None, max_length=1000
    )  # NULL after 15-day deletion

    # Processing info
    mode: UploadMode = Field(nullable=False)
    status: UploadStatus = Field(
        default=UploadStatus.PENDING, nullable=False, index=True
    )
    task_id: str | None = Field(default=None, max_length=100)  # Celery task ID
    mapping_config: dict | None = Field(
        default=None, sa_column=Column(JSON)
    )  # JSON column mapping
    format_config: dict | None = Field(
        default=None, sa_column=Column(JSON)
    )  # JSON format settings

    # Story 4-10: Chilean POS Detection Badge - detected POS system persistence
    detected_pos_system: str | None = Field(
        default=None,
        max_length=100,
        description="Detected POS system: defontana, buk, nubox, siigo, generic_chilean, or null",
    )

    # Results
    rows_total: int | None = Field(default=None)
    rows_processed: int | None = Field(default=None)
    rows_rejected: int | None = Field(default=None)
    rejection_rate: float | None = Field(default=None)  # Will be Numeric in DB
    processing_time_ms: int | None = Field(default=None)
    error_log: str | None = Field(default=None)

    # Quality metrics
    completeness_score: float | None = Field(default=None)  # Will be Numeric in DB
    anomaly_count: int = Field(default=0, nullable=False)
    quality_score: QualityScore | None = Field(default=None)

    # Data date range (populated after processing)
    # Shows the min/max transaction dates in the uploaded data
    data_date_min: datetime | None = Field(default=None)
    data_date_max: datetime | None = Field(default=None)

    # Timestamps
    uploaded_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    validated_at: datetime | None = Field(default=None)
    processed_at: datetime | None = Field(default=None)
    aggregated_at: datetime | None = Field(default=None)
    file_deleted_at: datetime | None = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Transaction(SQLModel, table=True):
    """
    Transaction model for storing raw transaction data from CSV uploads.

    Story 4.5: Background CSV Processing with Celery & Transactions Table Import
    Updated with full schema for CSV upload processing (AC#8)
    """

    __tablename__ = "transaction"
    __table_args__ = (
        # UNIQUE constraint for duplicate prevention (AC#7, AC#8)
        # Prevents duplicate transactions at database level
        UniqueConstraint(
            "company_id",
            "transaction_id",
            "transaction_dt",
            name="uq_transaction_company_tx_dt",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    company_id: int = Field(foreign_key="companies.id", index=True, nullable=False)
    location_id: int = Field(foreign_key="locations.id", index=True, nullable=False)
    upload_id: int | None = Field(default=None, foreign_key="uploads.id", index=True)

    # Required fields (from CSV mapping)
    transaction_dt: datetime = Field(index=True, nullable=False)
    transaction_id: str = Field(max_length=255, index=True, nullable=False)
    product_id: str = Field(max_length=255, nullable=False)
    quantity: float = Field(
        nullable=False
    )  # Will be Numeric in DB (migration handles conversion)
    price_total: float = Field(nullable=False)  # Will be Numeric in DB

    # Optional fields
    trans_type: str | None = Field(default=None, max_length=100)
    customer_id: str | None = Field(default=None, max_length=255)
    description: str | None = Field(default=None)
    category: str | None = Field(default=None, max_length=255)
    unit_type: str | None = Field(default=None, max_length=50)
    stock_level: int | None = Field(default=None)

    # Inferable/calculated fields
    cost_unit: float | None = Field(default=None)  # Will be Numeric in DB
    cost_total: float | None = Field(default=None)  # Will be Numeric in DB
    price_unit: float | None = Field(default=None)  # Will be Numeric in DB
    margin: float | None = Field(default=None)  # Will be Numeric in DB
    discount_total: float = Field(default=0, nullable=False)  # Will be Numeric in DB
    commission_total: float = Field(default=0, nullable=False)  # Will be Numeric in DB

    # =========================================================================
    # Enriched fields (gabeda_core) - Story 4.5 Integration
    # Calculated during enrichment pipeline, stored for fast filtering/queries
    # =========================================================================

    # Time features (extracted from transaction_dt)
    hour: int | None = Field(default=None)  # 0-23
    dt_weekday: int | None = Field(default=None)  # 0=Monday, 6=Sunday
    dt_weekday_name: str | None = Field(default=None, max_length=10)  # Monday-Sunday
    dt_quarter: int | None = Field(default=None)  # 1-4
    dt_weekofyear: int | None = Field(default=None)  # 1-52

    # Time period flags (boolean features for filtering)
    is_morning: bool | None = Field(default=None)  # 5:00-10:59
    is_afternoon: bool | None = Field(default=None)  # 12:00-16:59
    is_evening: bool | None = Field(default=None)  # 17:00-21:59
    is_night: bool | None = Field(default=None)  # 22:00-4:59
    is_weekend: bool | None = Field(default=None)  # Saturday/Sunday
    is_month_start: bool | None = Field(default=None)  # day <= 3
    is_month_end: bool | None = Field(default=None)  # day >= 28

    # Margin features (profitability calculations)
    margin_unit: float | None = Field(default=None)  # price_unit - cost_unit
    margin_unit_pct: float | None = Field(
        default=None
    )  # margin_unit / price_unit * 100
    margin_total_pct: float | None = Field(default=None)  # margin / price_total * 100

    # Enrichment metadata
    enriched_at: datetime | None = Field(default=None)  # When enrichment was run

    # Metadata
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


# ============================================================================
# Audit Logging Models (Story 4.5.1 - Data Deletion)
# ============================================================================


class AuditLog(SQLModel, table=True):
    """
    Audit log model for compliance tracking.

    Story 4.5.1: Data Deletion by Time Period
    Stores audit trail for data deletion and other sensitive operations (AC#7)

    Fields:
    - action: Type of action (e.g., 'data_deletion', 'data_export')
    - user_id: User who performed action (SET NULL on user delete for compliance)
    - company_id: Company scope (CASCADE on company delete)
    - location_id: Location scope if applicable (SET NULL on location delete)
    - details: JSONB with action-specific metadata
    - created_at: Timestamp of action
    """

    __tablename__ = "audit_logs"

    id: int | None = Field(default=None, primary_key=True)
    action: str = Field(max_length=50, nullable=False, index=True)
    user_id: uuid.UUID | None = Field(
        default=None, foreign_key="user.id", ondelete="SET NULL", index=True
    )
    company_id: int = Field(
        foreign_key="companies.id", nullable=False, ondelete="CASCADE", index=True
    )
    location_id: int | None = Field(
        default=None, foreign_key="locations.id", ondelete="SET NULL"
    )
    details: dict = Field(
        sa_column=Column(
            "details", sqlalchemy.dialects.postgresql.JSONB, nullable=False
        ),
        description="Action-specific details (deletion period, count, etc.)",
    )
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


# ============================================================================
# Aggregate Tables (Story 4.6 - Multi-Temporal Aggregation Pipeline)
# ============================================================================


class AggregateBase(SQLModel):
    """
    Base class for aggregate tables.

    Story 4.6: Multi-Temporal Aggregation Pipeline (The Moat)
    Each aggregate table stores pre-calculated metrics for a specific time granularity.
    """

    # Foreign keys
    company_id: int = Field(
        foreign_key="companies.id", nullable=False, ondelete="CASCADE", index=True
    )
    location_id: int = Field(
        foreign_key="locations.id", nullable=False, ondelete="CASCADE", index=True
    )

    # Period timestamp
    period_start: datetime = Field(nullable=False)

    # Metrics (AC#3)
    revenue_sum: float = Field(default=0.0, nullable=False)
    transaction_count: int = Field(default=0, nullable=False)
    avg_transaction_value: float | None = Field(default=None)
    quantity_sum: float | None = Field(default=None)
    cost_sum: float | None = Field(default=None)
    margin_sum: float | None = Field(default=None)

    # Growth metrics (vs previous period)
    revenue_growth_pct: float | None = Field(default=None)
    transaction_growth_pct: float | None = Field(default=None)

    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class AggregateHourly(AggregateBase, table=True):
    """Hourly aggregates - last 7 days (168 hours)"""

    __tablename__ = "aggregates_hourly"
    __table_args__ = (
        UniqueConstraint(
            "company_id",
            "location_id",
            "period_start",
            name="uq_aggregates_hourly_company_location_period",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)


class AggregateDaily(AggregateBase, table=True):
    """Daily aggregates - last 90 days"""

    __tablename__ = "aggregates_daily"
    __table_args__ = (
        UniqueConstraint(
            "company_id",
            "location_id",
            "period_start",
            name="uq_aggregates_daily_company_location_period",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)


class AggregateWeekly(AggregateBase, table=True):
    """Weekly aggregates - last 52 weeks"""

    __tablename__ = "aggregates_weekly"
    __table_args__ = (
        UniqueConstraint(
            "company_id",
            "location_id",
            "period_start",
            name="uq_aggregates_weekly_company_location_period",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)


class AggregateMonthly(AggregateBase, table=True):
    """Monthly aggregates - all time"""

    __tablename__ = "aggregates_monthly"
    __table_args__ = (
        UniqueConstraint(
            "company_id",
            "location_id",
            "period_start",
            name="uq_aggregates_monthly_company_location_period",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)


class AggregateQuarterly(AggregateBase, table=True):
    """Quarterly aggregates - all time"""

    __tablename__ = "aggregates_quarterly"
    __table_args__ = (
        UniqueConstraint(
            "company_id",
            "location_id",
            "period_start",
            name="uq_aggregates_quarterly_company_location_period",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)


class AggregateYearly(AggregateBase, table=True):
    """Yearly aggregates - all time"""

    __tablename__ = "aggregates_yearly"
    __table_args__ = (
        UniqueConstraint(
            "company_id",
            "location_id",
            "period_start",
            name="uq_aggregates_yearly_company_location_period",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)


# ============================================================================
# Performance Index Models (Story 6-1: Performance Index Calculation Engine)
# ============================================================================


class PerformanceTier(str, enum.Enum):
    """Performance tier enumeration for ranking companies.

    Tiers are assigned based on percentile ranking within sector:
    - TOP_10: Top 10% performers (score >= 90th percentile)
    - TOP_25: Top 25% performers (score >= 75th percentile)
    - TOP_50: Top 50% performers (score >= 50th percentile)
    - REST: Below median performers
    """

    TOP_10 = "top_10"
    TOP_25 = "top_25"
    TOP_50 = "top_50"
    REST = "rest"


class Sector(SQLModel, table=True):
    """
    Industry sector reference table.

    Story 6-1: Performance Index Calculation Engine
    Contains Chilean industry sectors for benchmarking companies.
    """

    __tablename__ = "sectors"

    id: int | None = Field(default=None, primary_key=True)
    code: str = Field(max_length=50, nullable=False, unique=True, index=True)
    name_es: str = Field(max_length=100, nullable=False, description="Spanish name")
    name_en: str = Field(max_length=100, nullable=False, description="English name")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class SectorAverage(SQLModel, table=True):
    """
    Monthly sector revenue averages for benchmarking.

    Story 6-1: Performance Index Calculation Engine (AC#1, AC#2)
    Story 7-1: K-Anonymity Aggregation Engine (AC#4, AC#7)
    - Calculated nightly from opt-in companies
    - Only created when k≥5 companies exist (k-anonymity)
    - Stores avg_monthly_revenue, percentiles for score calculation
    - Database constraint: company_count >= 5 OR is_demo_data = TRUE
    """

    __tablename__ = "sector_averages"
    __table_args__ = (
        UniqueConstraint(
            "sector_id",
            "period_month",
            name="uq_sector_averages_sector_period",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    sector_id: int = Field(foreign_key="sectors.id", nullable=False, index=True)
    period_month: datetime = Field(
        nullable=False, description="First day of month for this average"
    )
    avg_monthly_revenue: float = Field(
        nullable=False, description="Average monthly revenue across sector companies"
    )
    companies_in_calculation: int = Field(
        nullable=False, description="Number of companies in calculation (k-anonymity)"
    )
    total_revenue_sum: float = Field(
        nullable=False, description="Sum of all company revenues for this period"
    )
    # Story 7-1: Percentile columns for benchmarking (AC#4)
    median_revenue: float | None = Field(
        default=None, description="50th percentile revenue"
    )
    p25_revenue: float | None = Field(
        default=None, description="25th percentile revenue"
    )
    p75_revenue: float | None = Field(
        default=None, description="75th percentile revenue"
    )
    p90_revenue: float | None = Field(
        default=None, description="90th percentile revenue"
    )
    # Story 7-1/7-6: Demo data flag for cold start (AC#7)
    is_demo_data: bool = Field(
        default=False,
        description="True if using demo data (below k-anonymity threshold)",
    )
    calculated_at: datetime = Field(default_factory=datetime.utcnow)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class PerformanceScore(SQLModel, table=True):
    """
    Monthly company performance scores.

    Story 6-1: Performance Index Calculation Engine (AC#3, AC#4)
    - Score formula: (company_avg / sector_avg) * 100
    - Stores all score components for transparency
    - Tier assigned based on percentile ranking
    """

    __tablename__ = "performance_scores"
    __table_args__ = (
        UniqueConstraint(
            "company_id",
            "period_month",
            name="uq_performance_scores_company_period",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    company_id: int = Field(
        foreign_key="companies.id", nullable=False, ondelete="CASCADE", index=True
    )
    sector_id: int = Field(
        foreign_key="sectors.id", nullable=False, ondelete="CASCADE", index=True
    )
    period_month: datetime = Field(
        nullable=False, description="First day of month for this score"
    )

    # Score components (AC#4)
    company_avg_revenue: float = Field(
        nullable=False, description="Company's average monthly revenue"
    )
    sector_avg_revenue: float = Field(
        nullable=False, description="Sector average revenue at calculation time"
    )
    score: float = Field(
        nullable=False, description="Performance score = (company/sector)*100"
    )
    companies_in_sector: int = Field(
        nullable=False, description="Number of companies in sector at calculation time"
    )

    # Tier assignment
    tier: str = Field(
        max_length=20,
        nullable=False,
        description="Performance tier: top_10, top_25, top_50, rest",
    )

    # Timestamps
    calculated_at: datetime = Field(default_factory=datetime.utcnow)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
