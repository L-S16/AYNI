"""
Tests for email provider functionality (console and SendGrid)

Tests AC#2 (console provider) and AC#3 (SendGrid provider)
"""

from unittest.mock import MagicMock, patch

import pytest

from app.core.config import settings
from app.utils import send_email


class TestConsoleEmailProvider:
    """Test email console provider for local development (AC#2)"""

    @pytest.fixture(autouse=True)
    def setup_console_mode(self):
        """Set EMAIL_PROVIDER to console for these tests"""
        original_provider = settings.EMAIL_PROVIDER
        settings.EMAIL_PROVIDER = "console"
        yield
        settings.EMAIL_PROVIDER = original_provider

    def test_console_provider_prints_email(self, capsys):
        """Test that console provider prints email to stdout"""
        # Arrange
        email_to = "test@example.com"
        subject = "Test Email"
        html_content = "<p>Test content</p>"

        # Act
        send_email(email_to=email_to, subject=subject, html_content=html_content)
        captured = capsys.readouterr()

        # Assert
        assert "[LOCAL DEV EMAIL]" in captured.out
        assert email_to in captured.out
        assert subject in captured.out
        assert "Content preview:" in captured.out

    def test_console_provider_extracts_password_reset_link(self, capsys):
        """Test that console provider extracts and displays password reset link"""
        # Arrange
        email_to = "user@example.com"
        subject = "Password Reset"
        reset_link = "http://localhost:5173/reset-password?token=abc123xyz"
        html_content = f'<html><a href="{reset_link}">Reset Password</a></html>'

        # Act
        send_email(email_to=email_to, subject=subject, html_content=html_content)
        captured = capsys.readouterr()

        # Assert
        assert "Link:" in captured.out
        assert reset_link in captured.out

    def test_console_provider_extracts_verification_link(self, capsys):
        """Test that console provider extracts and displays email verification link"""
        # Arrange
        email_to = "newuser@example.com"
        subject = "Verify Your Email"
        verify_link = "http://localhost:5173/auth/verify?token=verify123"
        html_content = f'<html><a href="{verify_link}">Verify Email</a></html>'

        # Act
        send_email(email_to=email_to, subject=subject, html_content=html_content)
        captured = capsys.readouterr()

        # Assert
        assert "Link:" in captured.out
        assert verify_link in captured.out

    def test_console_provider_shows_formatted_output(self, capsys):
        """Test that console provider uses clear formatting with borders"""
        # Arrange
        email_to = "test@example.com"
        subject = "Test Email"
        html_content = "<p>Test</p>"

        # Act
        send_email(email_to=email_to, subject=subject, html_content=html_content)
        captured = capsys.readouterr()

        # Assert - check for border characters
        assert "=" * 70 in captured.out
        assert "-" * 70 in captured.out

    def test_console_provider_does_not_send_external_emails(self):
        """Test that console provider does NOT call SendGrid or any external service"""
        # Arrange
        email_to = "test@example.com"
        subject = "Test Email"
        html_content = "<p>Test</p>"

        # Act - if this tried to send via SendGrid, it would fail
        # Since we don't have SENDGRID_API_KEY set, any actual send would error
        with patch("app.utils.SendGridAPIClient") as mock_sg:
            send_email(email_to=email_to, subject=subject, html_content=html_content)

            # Assert - SendGrid should never be called in console mode
            mock_sg.assert_not_called()


class TestSendGridEmailProvider:
    """Test SendGrid email provider for production (AC#3)"""

    @pytest.fixture(autouse=True)
    def setup_sendgrid_mode(self):
        """Set EMAIL_PROVIDER to sendgrid for these tests"""
        original_provider = settings.EMAIL_PROVIDER
        original_api_key = settings.SENDGRID_API_KEY
        settings.EMAIL_PROVIDER = "sendgrid"
        settings.SENDGRID_API_KEY = "test-api-key-12345"
        yield
        settings.EMAIL_PROVIDER = original_provider
        settings.SENDGRID_API_KEY = original_api_key

    def test_sendgrid_provider_sends_email(self):
        """Test that SendGrid provider sends actual email"""
        # Arrange
        email_to = "recipient@example.com"
        subject = "Production Email"
        html_content = "<p>Production content</p>"

        # Mock SendGrid API
        with patch("app.utils.SendGridAPIClient") as mock_sg_client:
            mock_sg = MagicMock()
            mock_response = MagicMock()
            mock_response.status_code = 202
            mock_response.headers = {"X-Message-Id": "msg123"}
            mock_sg.send.return_value = mock_response
            mock_sg_client.return_value = mock_sg

            # Act
            send_email(email_to=email_to, subject=subject, html_content=html_content)

            # Assert - SendGrid was called
            mock_sg_client.assert_called_once_with("test-api-key-12345")
            mock_sg.send.assert_called_once()

    def test_sendgrid_provider_logs_message_id(self, caplog):
        """Test that SendGrid provider logs message ID on success"""
        # Arrange
        email_to = "recipient@example.com"
        subject = "Test Email"
        html_content = "<p>Test</p>"
        message_id = "SG-12345-67890"

        # Mock SendGrid API
        with patch("app.utils.SendGridAPIClient") as mock_sg_client:
            mock_sg = MagicMock()
            mock_response = MagicMock()
            mock_response.status_code = 202
            mock_response.headers = {"X-Message-Id": message_id}
            mock_sg.send.return_value = mock_response
            mock_sg_client.return_value = mock_sg

            # Act
            send_email(email_to=email_to, subject=subject, html_content=html_content)

            # Assert - message ID logged
            assert message_id in caplog.text
            assert "[sendgrid]" in caplog.text

    def test_sendgrid_provider_raises_on_failure(self):
        """Test that SendGrid provider raises error on send failure"""
        # Arrange
        email_to = "recipient@example.com"
        subject = "Test Email"
        html_content = "<p>Test</p>"

        # Mock SendGrid API to fail
        with patch("app.utils.SendGridAPIClient") as mock_sg_client:
            mock_sg = MagicMock()
            mock_sg.send.side_effect = Exception("SendGrid API error")
            mock_sg_client.return_value = mock_sg

            # Act & Assert
            with pytest.raises(RuntimeError, match="Failed to send email via SendGrid"):
                send_email(
                    email_to=email_to, subject=subject, html_content=html_content
                )

    def test_sendgrid_provider_requires_api_key(self):
        """Test that SendGrid provider raises error if API key missing"""
        # Arrange
        original_api_key = settings.SENDGRID_API_KEY
        original_from_email = settings.EMAILS_FROM_EMAIL
        settings.SENDGRID_API_KEY = None
        settings.EMAILS_FROM_EMAIL = "test@example.com"  # Set this so emails_enabled would be true if API key existed
        email_to = "recipient@example.com"
        subject = "Test Email"
        html_content = "<p>Test</p>"

        # Act & Assert - should fail with assertion error since emails_enabled returns False
        with pytest.raises(AssertionError, match="no provided configuration"):
            send_email(email_to=email_to, subject=subject, html_content=html_content)

        # Cleanup
        settings.SENDGRID_API_KEY = original_api_key
        settings.EMAILS_FROM_EMAIL = original_from_email

    def test_sendgrid_provider_logs_errors(self, caplog):
        """Test that SendGrid provider logs detailed errors on failure"""
        # Arrange
        email_to = "recipient@example.com"
        subject = "Test Email"
        html_content = "<p>Test</p>"
        error_message = "Rate limit exceeded"

        # Mock SendGrid API to fail
        with patch("app.utils.SendGridAPIClient") as mock_sg_client:
            mock_sg = MagicMock()
            mock_sg.send.side_effect = Exception(error_message)
            mock_sg_client.return_value = mock_sg

            # Act
            with pytest.raises(RuntimeError):
                send_email(
                    email_to=email_to, subject=subject, html_content=html_content
                )

            # Assert - error logged
            assert error_message in caplog.text
            assert email_to in caplog.text


class TestEmailProviderConfiguration:
    """Test EMAIL_PROVIDER configuration validation (AC#4)"""

    def test_invalid_email_provider_raises_error(self):
        """Test that invalid EMAIL_PROVIDER value raises ValueError"""
        # Arrange
        original_provider = settings.EMAIL_PROVIDER
        settings.EMAIL_PROVIDER = "invalid_provider"  # type: ignore
        email_to = "test@example.com"
        subject = "Test"
        html_content = "<p>Test</p>"

        # Act & Assert
        with pytest.raises(ValueError, match="Invalid EMAIL_PROVIDER"):
            send_email(email_to=email_to, subject=subject, html_content=html_content)

        # Cleanup
        settings.EMAIL_PROVIDER = original_provider

    def test_console_provider_always_enabled(self):
        """Test that console provider is always enabled (no external config needed)"""
        # Arrange
        original_provider = settings.EMAIL_PROVIDER
        original_api_key = settings.SENDGRID_API_KEY
        settings.EMAIL_PROVIDER = "console"
        settings.SENDGRID_API_KEY = None

        # Act
        emails_enabled = settings.emails_enabled

        # Assert
        assert emails_enabled is True

        # Cleanup
        settings.EMAIL_PROVIDER = original_provider
        settings.SENDGRID_API_KEY = original_api_key

    def test_sendgrid_provider_requires_config(self):
        """Test that SendGrid provider requires API key and from email"""
        # Arrange
        original_provider = settings.EMAIL_PROVIDER
        original_api_key = settings.SENDGRID_API_KEY
        original_from_email = settings.EMAILS_FROM_EMAIL
        settings.EMAIL_PROVIDER = "sendgrid"
        settings.SENDGRID_API_KEY = None
        settings.EMAILS_FROM_EMAIL = None

        # Act
        emails_enabled = settings.emails_enabled

        # Assert
        assert emails_enabled is False

        # Cleanup
        settings.EMAIL_PROVIDER = original_provider
        settings.SENDGRID_API_KEY = original_api_key
        settings.EMAILS_FROM_EMAIL = original_from_email
