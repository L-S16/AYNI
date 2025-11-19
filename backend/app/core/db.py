import logging
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlmodel import Session, create_engine, select

from app import crud
from app.core.config import settings
from app.models import User, UserCreate

logger = logging.getLogger(__name__)

# Async engine with connection pooling for production scalability
# Min connections: 5 (reduce cold start latency)
# Max connections: 20 (prevent connection exhaustion)
# Pool recycle: 3600s (1 hour) - recycle connections to avoid stale connections
# Timeout: 30s - max time to wait for connection from pool
async_engine = create_async_engine(
    str(settings.SQLALCHEMY_DATABASE_URI),
    echo=False,
    pool_pre_ping=True,  # Verify connections before using them
    pool_size=5,  # Min connections
    max_overflow=15,  # Max additional connections (total max = 20)
    pool_recycle=3600,  # Recycle connections after 1 hour
    pool_timeout=30,  # Wait up to 30s for connection
)

# Sync engine for backwards compatibility (migrations, scripts)
engine = create_engine(
    str(settings.SQLALCHEMY_DATABASE_URI).replace("+asyncpg", "+psycopg")
)

# Async session maker
async_session_maker = sessionmaker(
    async_engine, class_=AsyncSession, expire_on_commit=False
)


async def get_async_session():
    """Dependency for getting async database session"""
    async with async_session_maker() as session:
        yield session


# make sure all SQLModel models are imported (app.models) before initializing DB
# otherwise, SQLModel might fail to initialize relationships properly
# for more details: https://github.com/fastapi/full-stack-fastapi-template/issues/28


def init_db(session: Session) -> None:
    # Tables should be created with Alembic migrations
    # But if you don't want to use migrations, create
    # the tables un-commenting the next lines
    # from sqlmodel import SQLModel

    # This works because the models are already imported and registered from app.models
    # SQLModel.metadata.create_all(engine)

    # Create superuser if it doesn't exist
    user = session.exec(
        select(User).where(User.email == settings.FIRST_SUPERUSER)
    ).first()
    if not user:
        user_in = UserCreate(
            email=settings.FIRST_SUPERUSER,
            password=settings.FIRST_SUPERUSER_PASSWORD,
            is_superuser=True,
        )
        user = crud.create_user(session=session, user_create=user_in)

    # Create manual test user for bypassing async/sync test issues
    test_user = session.exec(
        select(User).where(User.email == "brownbullforest@gmail.com")
    ).first()
    if not test_user:
        from app.core.security import get_password_hash

        test_user = User(
            email="brownbullforest@gmail.com",
            hashed_password=get_password_hash("password.123"),
            is_superuser=True,  # Make test user a superuser for testing
            is_active=True,
            is_verified=True,  # Pre-verify test user
        )
        session.add(test_user)
        session.commit()
        session.refresh(test_user)


async def _apply_rls_policies_on_connection(conn) -> None:
    """
    Apply RLS policies using a raw connection (for use during table creation).

    This version is used when creating tables to avoid transaction isolation issues.
    """
    from pathlib import Path

    rls_policies_path = Path(__file__).parent.parent / "db" / "rls_policies.sql"

    if not rls_policies_path.exists():
        return

    with open(rls_policies_path) as f:
        rls_sql = f.read()

    # Split SQL into individual statements
    statements = []
    current_statement = []

    for line in rls_sql.split("\n"):
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue
        current_statement.append(line)
        if stripped.endswith(";"):
            statements.append("\n".join(current_statement))
            current_statement = []

    # Execute each statement
    for stmt in statements:
        if stmt.strip():
            try:
                await conn.execute(text(stmt))
            except Exception as e:
                error_msg = str(e).lower()
                if "already exists" in error_msg or "duplicate" in error_msg:
                    continue
                logger.error(f"ERROR applying RLS statement: {e}")
                logger.error(f"Statement: {stmt[:100]}...")
                raise


async def apply_rls_policies(
    session: AsyncSession, skip_table_check: bool = False
) -> None:
    """
    Apply Row-Level Security (RLS) policies to the database.

    This function reads and executes the RLS policies SQL file to enable
    tenant isolation at the database level. Should be called during test
    database initialization AFTER tables have been created.

    CRITICAL: RLS policies are required to prevent cross-tenant data leaks.

    Args:
        session: AsyncSession to use for executing RLS policies
        skip_table_check: If True, skip the table existence check (use when tables were just created)
    """
    rls_policies_path = Path(__file__).parent.parent / "db" / "rls_policies.sql"

    if not rls_policies_path.exists():
        # In production, RLS policies should be applied via migrations
        # In tests, we need to apply them explicitly
        return

    # Check if tables exist before applying RLS policies (unless skipped)
    if not skip_table_check:
        try:
            result = await session.execute(
                text(
                    "SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tablename = 'user'"
                )
            )
            users_table_exists = result.scalar_one_or_none()
            if not users_table_exists:
                # Tables don't exist yet, skip RLS application
                return
        except Exception:
            # If check fails, skip RLS application
            return

    with open(rls_policies_path) as f:
        rls_sql = f.read()

    # Split SQL into individual statements and execute one by one
    # asyncpg doesn't support multiple statements in a single execute()
    # Filter out comments and empty lines
    statements = []
    current_statement = []

    for line in rls_sql.split("\n"):
        stripped = line.strip()
        # Skip comments and empty lines
        if not stripped or stripped.startswith("--"):
            continue
        current_statement.append(line)
        # Check if statement is complete (ends with semicolon)
        if stripped.endswith(";"):
            statements.append("\n".join(current_statement))
            current_statement = []

    # Execute each statement separately
    # Allow "already exists" errors to pass, but re-raise other errors
    for stmt in statements:
        if stmt.strip():
            try:
                await session.execute(text(stmt))
            except Exception as e:
                # Only ignore "already exists" errors for policies/functions
                error_msg = str(e).lower()
                if "already exists" in error_msg or "duplicate" in error_msg:
                    # Policy/function already exists, safe to continue
                    continue
                # Re-raise other errors to surface configuration issues
                logger.error(f"ERROR applying RLS statement: {e}")
                logger.error(f"Statement: {stmt[:100]}...")
                raise

    await session.commit()


async def init_db_async(session: AsyncSession) -> None:
    """Async version of init_db for test fixtures using async sessions"""
    from sqlmodel import SQLModel

    # CRITICAL: Import ALL models before creating tables
    # SQLModel.metadata only includes models that have been imported
    import app.models  # noqa: F401 - Import all models to register them with metadata
    from app.core.security import get_password_hash
    from app.models import Tenant, UserRole

    # Create tables AND apply RLS policies in the same transaction
    # This ensures the session can see the tables when applying policies
    async with async_engine.begin() as conn:
        # Create tables first
        await conn.run_sync(SQLModel.metadata.create_all)

        # Apply RLS policies immediately in the same connection
        # This avoids transaction isolation issues
        await _apply_rls_policies_on_connection(conn)

    # Refresh the session to see the changes
    await session.commit()

    # Create default tenant if it doesn't exist (get first one, or create new)
    result = await session.execute(select(Tenant).limit(1))
    tenant = result.scalar_one_or_none()

    if not tenant:
        tenant = Tenant()
        session.add(tenant)
        await session.commit()
        await session.refresh(tenant)

    # Check if superuser exists
    result = await session.execute(
        select(User).where(User.email == settings.FIRST_SUPERUSER)
    )
    user = result.scalar_one_or_none()

    if not user:
        # Create superuser with tenant association
        user = User(
            email=settings.FIRST_SUPERUSER,
            hashed_password=get_password_hash(settings.FIRST_SUPERUSER_PASSWORD),
            is_superuser=True,
            is_active=True,
            is_verified=True,  # Superuser should be pre-verified
            tenant_id=tenant.id,  # Associate with default tenant
            role=UserRole.OWNER,  # Superuser should be owner
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
    elif user.tenant_id is None or user.role != UserRole.OWNER:
        # Update existing superuser to have tenant and owner role (for migration from old sync init_db)
        user.tenant_id = tenant.id
        user.is_verified = True  # Ensure verified
        user.role = UserRole.OWNER  # Superuser should always be owner
        session.add(user)
        await session.commit()
        await session.refresh(user)
