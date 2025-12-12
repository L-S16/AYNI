"""
Frontend smoke tests - verify the deployed frontend is accessible.

These tests verify that the frontend:
1. Returns HTTP 200
2. Contains expected HTML elements (React app container)
3. Responds within acceptable time (<5 seconds)

Run with:
    pytest tests/smoke/test_frontend_smoke.py -v

Override URL:
    FRONTEND_URL=https://staging.example.com pytest tests/smoke/test_frontend_smoke.py -v
"""

from __future__ import annotations

import os
import time

import httpx
import pytest

# Production URLs (defaults)
FRONTEND_URL = os.getenv("FRONTEND_URL", "https://ayni-frontend.onrender.com")
TIMEOUT = float(os.getenv("SMOKE_TEST_TIMEOUT", "10"))


class TestFrontendSmoke:
    """Frontend smoke test suite."""

    def test_frontend_loads(self) -> None:
        """Verify frontend URL returns HTTP 200.

        AC1: Frontend URL returns HTTP 200
        """
        response = httpx.get(
            FRONTEND_URL,
            timeout=TIMEOUT,
            follow_redirects=True,
        )

        assert response.status_code == 200, (
            f"Frontend returned {response.status_code} instead of 200.\n"
            f"URL: {FRONTEND_URL}\n"
            f"Response: {response.text[:500]}..."
        )

    def test_frontend_has_app_container(self) -> None:
        """Verify frontend contains React app mount point.

        AC1: Response contains expected HTML elements (login form, app container)
        """
        response = httpx.get(
            FRONTEND_URL,
            timeout=TIMEOUT,
            follow_redirects=True,
        )

        assert response.status_code == 200, f"Frontend returned {response.status_code}"

        # React apps mount to a root div
        # Check for common patterns
        html = response.text.lower()

        has_root = 'id="root"' in html or "id='root'" in html
        has_app = 'id="app"' in html or "id='app'" in html

        assert has_root or has_app, (
            "Frontend HTML missing app container.\n"
            'Expected: <div id="root"> or <div id="app">\n'
            f"Got (first 1000 chars): {response.text[:1000]}"
        )

    def test_frontend_has_script_tags(self) -> None:
        """Verify frontend includes JavaScript bundles.

        This indicates the build completed successfully.
        """
        response = httpx.get(
            FRONTEND_URL,
            timeout=TIMEOUT,
            follow_redirects=True,
        )

        assert response.status_code == 200, f"Frontend returned {response.status_code}"

        # Vite/React apps include script tags for JS bundles
        has_scripts = "<script" in response.text

        assert has_scripts, (
            "Frontend HTML missing <script> tags.\n"
            "This may indicate the build failed or assets are not being served.\n"
            f"Response (first 500 chars): {response.text[:500]}"
        )

    def test_frontend_response_time(self) -> None:
        """Verify frontend responds within acceptable time.

        AC1: Response time is <5 seconds
        """
        start = time.time()
        response = httpx.get(
            FRONTEND_URL,
            timeout=TIMEOUT,
            follow_redirects=True,
        )
        elapsed = time.time() - start

        assert response.status_code == 200, f"Frontend returned {response.status_code}"

        max_seconds = 5.0
        assert elapsed < max_seconds, (
            f"Frontend took {elapsed:.2f}s to respond (threshold: {max_seconds}s).\n"
            f"URL: {FRONTEND_URL}\n"
            "This may indicate performance issues or slow cold starts."
        )

    def test_frontend_no_server_error(self) -> None:
        """Verify frontend doesn't return server errors.

        This catches 5xx errors that might indicate deployment issues.
        """
        response = httpx.get(
            FRONTEND_URL,
            timeout=TIMEOUT,
            follow_redirects=True,
        )

        assert response.status_code < 500, (
            f"Frontend returned server error {response.status_code}.\n"
            f"URL: {FRONTEND_URL}\n"
            f"Response: {response.text[:500]}..."
        )


# Allow running directly
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
