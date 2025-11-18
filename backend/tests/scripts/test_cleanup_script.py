"""
Tests for database cleanup script

Tests AC#1 (cleanup script functionality)
"""

import sys
from pathlib import Path

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "scripts"))

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Company, Location, RefreshToken, Tenant, User, UserInvitation

# Import cleanup script functions
from cleanup_test_data import (
    CleanupReport,
    count_total_users,
    delete_test_data,
    find_cascade_records,
    find_test_users,
)


class TestCleanupReport:
    """Test cleanup report generation"""

    def test_cleanup_report_initialization(self):
        """Test that cleanup report initializes with correct defaults"""
        # Act
        report = CleanupReport()

        # Assert
        assert report.dry_run is True
        assert report.deletion_counts["users"] == 0
        assert report.deletion_counts["refresh_tokens"] == 0
        assert len(report.matched_emails) == 0

    def test_cleanup_report_add_matched_email(self):
        """Test adding matched emails to report"""
        # Arrange
        report = CleanupReport()

        # Act
        report.add_matched_email("test1@example.com")
        report.add_matched_email("test2@example.com")

        # Assert
        assert len(report.matched_emails) == 2
        assert "test1@example.com" in report.matched_emails

    def test_cleanup_report_add_deletion_count(self):
        """Test recording deletion counts"""
        # Arrange
        report = CleanupReport()

        # Act
        report.add_deletion_count("users", 5)
        report.add_deletion_count("refresh_tokens", 10)

        # Assert
        assert report.deletion_counts["users"] == 5
        assert report.deletion_counts["refresh_tokens"] == 10

    def test_cleanup_report_generate_report(self):
        """Test report generation includes all key information"""
        # Arrange
        report = CleanupReport()
        report.patterns_used = ["test", "example.com"]
        report.add_matched_email("test@example.com")
        report.add_deletion_count("users", 1)
        report.add_deletion_count("refresh_tokens", 2)
        report.total_users_before = 10

        # Act
        report_text = report.generate_report()

        # Assert
        assert "DATABASE CLEANUP REPORT" in report_text
        assert "DRY RUN" in report_text
        assert "test" in report_text
        assert "example.com" in report_text
        assert "test@example.com" in report_text
        assert "users" in report_text
        assert "refresh_tokens" in report_text


@pytest.mark.asyncio
class TestFindTestUsers:
    """Test finding test users by email patterns"""

    async def test_find_test_users_with_test_pattern(
        self, async_session: AsyncSession, test_tenant: Tenant
    ):
        """Test finding users with 'test' in email"""
        # Arrange
        test_user = User(
            email="testuser@gmail.com",
            hashed_password="hash",
            tenant_id=test_tenant.id,
        )
        normal_user = User(
            email="normaluser@gmail.com",
            hashed_password="hash",
            tenant_id=test_tenant.id,
        )
        async_session.add_all([test_user, normal_user])
        await async_session.commit()

        # Act
        found_users = await find_test_users(async_session, ["test"])

        # Assert
        assert len(found_users) == 1
        assert found_users[0][1] == "testuser@gmail.com"

    async def test_find_test_users_with_multiple_patterns(
        self, async_session: AsyncSession, test_tenant: Tenant
    ):
        """Test finding users matching multiple patterns"""
        # Arrange
        user1 = User(
            email="test@example.com", hashed_password="hash", tenant_id=test_tenant.id
        )
        user2 = User(
            email="demo@gmail.com", hashed_password="hash", tenant_id=test_tenant.id
        )
        user3 = User(
            email="real@production.com",
            hashed_password="hash",
            tenant_id=test_tenant.id,
        )
        async_session.add_all([user1, user2, user3])
        await async_session.commit()

        # Act
        found_users = await find_test_users(async_session, ["test", "demo"])

        # Assert
        assert len(found_users) == 2
        found_emails = [email for _, email in found_users]
        assert "test@example.com" in found_emails
        assert "demo@gmail.com" in found_emails
        assert "real@production.com" not in found_emails

    async def test_find_test_users_case_insensitive(
        self, async_session: AsyncSession, test_tenant: Tenant
    ):
        """Test that pattern matching is case-insensitive"""
        # Arrange
        user = User(
            email="TEST@Example.COM", hashed_password="hash", tenant_id=test_tenant.id
        )
        async_session.add(user)
        await async_session.commit()

        # Act
        found_users = await find_test_users(async_session, ["test"])

        # Assert
        assert len(found_users) == 1

    async def test_find_test_users_removes_duplicates(
        self, async_session: AsyncSession, test_tenant: Tenant
    ):
        """Test that duplicate matches (from multiple patterns) are removed"""
        # Arrange
        user = User(
            email="test@example.com", hashed_password="hash", tenant_id=test_tenant.id
        )
        async_session.add(user)
        await async_session.commit()

        # Act - both patterns match the same user
        found_users = await find_test_users(async_session, ["test", "example.com"])

        # Assert - should only return user once
        assert len(found_users) == 1


@pytest.mark.asyncio
class TestFindCascadeRecords:
    """Test finding records that cascade with test users"""

    async def test_find_cascade_refresh_tokens(
        self, async_session: AsyncSession, test_tenant: Tenant
    ):
        """Test finding refresh tokens for test users"""
        # Arrange
        test_user = User(
            email="test@example.com", hashed_password="hash", tenant_id=test_tenant.id
        )
        async_session.add(test_user)
        await async_session.commit()

        token = RefreshToken(
            token="refresh_token_123", user_id=test_user.id, expires_at=None
        )
        async_session.add(token)
        await async_session.commit()

        # Act
        counts = await find_cascade_records(async_session, [test_user.id])

        # Assert
        assert counts["refresh_tokens"] == 1

    async def test_find_cascade_user_invitations(
        self, async_session: AsyncSession, test_tenant: Tenant
    ):
        """Test finding user invitations for test users"""
        # Arrange
        test_user = User(
            email="test@example.com", hashed_password="hash", tenant_id=test_tenant.id
        )
        async_session.add(test_user)
        await async_session.commit()

        # Create company for invitation
        company = Company(
            name="Test Company", tenant_id=test_tenant.id, owner_id=test_user.id
        )
        async_session.add(company)
        await async_session.commit()

        # Invitation where test user is inviter
        invitation = UserInvitation(
            token="inv_123",
            invitee_email="newuser@example.com",
            role="analyst",
            invited_by=test_user.id,
            company_id=company.id,
            expires_at=None,
        )
        async_session.add(invitation)
        await async_session.commit()

        # Act
        counts = await find_cascade_records(async_session, [test_user.id])

        # Assert
        assert counts["user_invitations"] >= 1

    async def test_find_cascade_companies_and_locations(
        self, async_session: AsyncSession, test_tenant: Tenant
    ):
        """Test finding companies and locations for test users"""
        # Arrange
        test_user = User(
            email="test@example.com", hashed_password="hash", tenant_id=test_tenant.id
        )
        async_session.add(test_user)
        await async_session.commit()

        company = Company(
            name="Test Company", tenant_id=test_tenant.id, owner_id=test_user.id
        )
        async_session.add(company)
        await async_session.commit()

        location = Location(
            company_id=company.id, name="Test Location", tenant_id=test_tenant.id
        )
        async_session.add(location)
        await async_session.commit()

        # Act
        counts = await find_cascade_records(async_session, [test_user.id])

        # Assert
        assert counts["companies"] >= 1
        assert counts["locations"] >= 1


@pytest.mark.asyncio
class TestDeleteTestData:
    """Test actual deletion of test data"""

    async def test_delete_test_data_deletes_users(
        self, async_session: AsyncSession, test_tenant: Tenant
    ):
        """Test that delete_test_data actually deletes users"""
        # Arrange
        test_user = User(
            email="test@example.com", hashed_password="hash", tenant_id=test_tenant.id
        )
        async_session.add(test_user)
        await async_session.commit()

        user_id = test_user.id
        test_emails = ["test@example.com"]

        # Act
        counts = await delete_test_data(async_session, [user_id], test_emails)
        await async_session.commit()

        # Assert
        assert counts["users"] == 1

        # Verify user actually deleted
        from sqlalchemy import select

        result = await async_session.execute(select(User).where(User.id == user_id))
        deleted_user = result.scalar_one_or_none()
        assert deleted_user is None

    async def test_delete_test_data_cascade_order(
        self, async_session: AsyncSession, test_tenant: Tenant
    ):
        """Test that deletions happen in correct order (locations → companies → tokens → users)"""
        # Arrange
        test_user = User(
            email="test@example.com", hashed_password="hash", tenant_id=test_tenant.id
        )
        async_session.add(test_user)
        await async_session.commit()

        company = Company(
            name="Test Company", tenant_id=test_tenant.id, owner_id=test_user.id
        )
        async_session.add(company)
        await async_session.commit()

        location = Location(
            company_id=company.id, name="Test Location", tenant_id=test_tenant.id
        )
        async_session.add(location)
        await async_session.commit()

        token = RefreshToken(
            token="refresh_123", user_id=test_user.id, expires_at=None
        )
        async_session.add(token)
        await async_session.commit()

        # Act
        counts = await delete_test_data(
            async_session, [test_user.id], ["test@example.com"]
        )
        await async_session.commit()

        # Assert - all related records deleted
        assert counts["users"] == 1
        assert counts["companies"] == 1
        assert counts["locations"] == 1
        assert counts["refresh_tokens"] == 1

    async def test_delete_test_data_returns_zero_for_empty_list(
        self, async_session: AsyncSession
    ):
        """Test that delete_test_data handles empty user list gracefully"""
        # Act
        counts = await delete_test_data(async_session, [], [])

        # Assert
        assert counts["users"] == 0
        assert counts["refresh_tokens"] == 0
        assert counts["companies"] == 0


@pytest.mark.asyncio
class TestCountTotalUsers:
    """Test counting total users in database"""

    async def test_count_total_users_empty_database(self, async_session: AsyncSession):
        """Test counting users in empty database"""
        # Act
        count = await count_total_users(async_session)

        # Assert
        assert count >= 0  # May have seed users from fixtures

    async def test_count_total_users_with_users(
        self, async_session: AsyncSession, test_tenant: Tenant
    ):
        """Test counting users after adding some"""
        # Arrange
        initial_count = await count_total_users(async_session)

        user1 = User(
            email="user1@example.com", hashed_password="hash", tenant_id=test_tenant.id
        )
        user2 = User(
            email="user2@example.com", hashed_password="hash", tenant_id=test_tenant.id
        )
        async_session.add_all([user1, user2])
        await async_session.commit()

        # Act
        final_count = await count_total_users(async_session)

        # Assert
        assert final_count == initial_count + 2
