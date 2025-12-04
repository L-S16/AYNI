"""
Conftest for Celery worker tests.

Celery tasks use synchronous database sessions, so these tests require sync fixtures.

IMPORTANT: This conftest overrides async autouse fixtures from parent conftest.py
to prevent async event loop conflicts with sync worker tests.
"""

import uuid

import pytest
from sqlmodel import Session

from app.core.db import engine, init_db
from app.models import Company, Location, Tenant, User


# Override parent async autouse fixtures to prevent event loop conflicts
@pytest.fixture(scope="function", autouse=True)
def async_db_session_init():
    """Override parent async fixture - workers use sync sessions only"""
    yield None


@pytest.fixture(autouse=True)
def clear_redis():
    """Override parent async fixture - workers use sync sessions only"""
    yield None


@pytest.fixture(scope="function")
def sync_db() -> Session:
    """
    Synchronous database session for Celery worker tests.

    Celery tasks use synchronous SQLModel Session, not async AsyncSession.
    This fixture provides a sync session for testing worker tasks.

    NOTE: We drop and recreate all tables to ensure schema matches current models.
    This is necessary because SQLModel.metadata.create_all() doesn't alter existing tables.
    """
    from sqlmodel import SQLModel

    # Import all models to register them with metadata
    import app.models  # noqa: F401

    # Drop all tables to ensure clean schema (Option A: Drop and recreate)
    # This ensures the transaction table has upload_id and all latest columns
    SQLModel.metadata.drop_all(engine)

    # Recreate tables with current model schema
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        # init_db creates superuser and test users (brownbullforest@gmail.com)
        init_db(session)
        yield session


@pytest.fixture(scope="function")
def test_user(sync_db: Session):
    """Create a test user for worker tests"""
    user = User(
        id=uuid.uuid4(),
        email=f"worker-test-{uuid.uuid4().hex[:8]}@example.com",
        full_name="Worker Test User",
        hashed_password="fakehash",
        is_verified=True,
        is_active=True,
    )
    sync_db.add(user)
    sync_db.commit()
    sync_db.refresh(user)
    return user


@pytest.fixture(scope="function")
def test_company(sync_db: Session, test_user):
    """Create a test company with default location for worker tests"""
    # Create tenant first
    tenant = Tenant(
        id=uuid.uuid4().int % (10**9),  # Generate random tenant ID
        name=f"Worker Test Tenant {uuid.uuid4().hex[:8]}",
    )
    sync_db.add(tenant)
    sync_db.commit()
    sync_db.refresh(tenant)

    # Create company
    company = Company(
        tenant_id=tenant.id,
        name=f"Worker Test Company {uuid.uuid4().hex[:8]}",
        country="CL",
        identifier=f"12.345.{uuid.uuid4().int % 1000:03d}-9",  # Unique identifier
        industry="Retail",
        is_demo=False,
    )
    sync_db.add(company)
    sync_db.commit()
    sync_db.refresh(company)

    # Create default location
    location = Location(
        company_id=company.id,
        name="Main Location",
        address="123 Test St",
        is_primary=True,
    )
    sync_db.add(location)
    sync_db.commit()
    sync_db.refresh(location)

    # Attach location as attribute for easy access (not a model field)
    company._default_location = location

    return company
