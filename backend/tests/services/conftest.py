"""
Conftest for service unit tests.

Service unit tests are pure Python tests that don't require database access.
This conftest prevents the parent's autouse async fixture from trying to
connect to the database for these synchronous-only tests.
"""

import pytest_asyncio


# Override the async_db_session_init fixture from parent conftest
# by creating a same-named fixture that does nothing
@pytest_asyncio.fixture(scope="function", autouse=True)
async def async_db_session_init():
    """
    Override the async_db_session_init fixture from parent conftest.
    Service unit tests are pure Python tests that don't need database.
    """
    yield None
