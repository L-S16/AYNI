#!/usr/bin/env python3
"""Test SMTP email sending directly"""
# ruff: noqa: T201
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

# SMTP configuration from environment variables
SMTP_HOST = os.getenv("SMTP_HOST", "smtp-relay.brevo.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
FROM_EMAIL = os.getenv("EMAILS_FROM_EMAIL")
FROM_NAME = os.getenv("EMAILS_FROM_NAME", "Ayni Support")
TO_EMAIL = os.getenv("TEST_EMAIL", "brownbullforest@gmail.com")


def test_smtp():
    """Test SMTP connection and send test email"""
    # Validate required environment variables
    if not SMTP_USER or not SMTP_PASSWORD or not FROM_EMAIL:
        print("❌ Error: Missing required environment variables")
        print("Required: SMTP_USER, SMTP_PASSWORD, EMAILS_FROM_EMAIL")
        print("\nExample usage:")
        print("  export SMTP_USER=your-email@example.com")
        print("  export SMTP_PASSWORD=your-smtp-password")
        print("  export EMAILS_FROM_EMAIL=noreply@example.com")
        print("  python backend/test_smtp.py")
        return

    print(f"Testing SMTP connection to {SMTP_HOST}:{SMTP_PORT}")
    print(f"From: {FROM_NAME} <{FROM_EMAIL}>")
    print(f"To: {TO_EMAIL}")
    print()

    try:
        # Create message
        msg = MIMEMultipart()
        msg["From"] = f"{FROM_NAME} <{FROM_EMAIL}>"
        msg["To"] = TO_EMAIL
        msg["Subject"] = "Test Email from Ayni"

        body = """
        <html>
        <body>
        <h1>Test Email</h1>
        <p>This is a test email from Ayni to verify SMTP configuration.</p>
        <p>If you received this, the SMTP setup is working correctly!</p>
        </body>
        </html>
        """
        msg.attach(MIMEText(body, "html"))

        # Connect to SMTP server
        print("Connecting to SMTP server...")
        server = smtplib.SMTP(SMTP_HOST, SMTP_PORT)
        server.set_debuglevel(1)  # Enable debug output

        print("\nStarting TLS...")
        server.starttls()

        print("\nLogging in...")
        server.login(SMTP_USER, SMTP_PASSWORD)

        print("\nSending email...")
        result = server.sendmail(FROM_EMAIL, TO_EMAIL, msg.as_string())

        print("\nClosing connection...")
        server.quit()

        print("\n✅ Email sent successfully!")
        print(f"Result: {result}")

    except Exception as e:
        print(f"\n❌ Error: {type(e).__name__}: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    test_smtp()
