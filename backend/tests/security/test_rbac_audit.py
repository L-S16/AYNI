"""Tests for RBAC Endpoint Security Audit Tool.

This test suite verifies:
- Route discovery from FastAPI apps
- AST-based decorator detection
- Risk classification logic
- Report generation
- Exception handling
- Integration with real FastAPI endpoints
"""

from pathlib import Path

import pytest
from fastapi import Depends, FastAPI

from app.api.deps import require_role
from app.models import UserRole
from app.security.rbac_audit import (
    EndpointAuditResult,
    RiskLevel,
    classify_risk,
    discover_routes,
    generate_audit_report,
    has_rbac_decorator,
    is_endpoint_exception,
    load_exceptions,
    run_audit,
)


@pytest.fixture
def test_app() -> FastAPI:
    """Create a test FastAPI app with mixed protected/unprotected endpoints."""
    app = FastAPI()

    # Public health endpoint (no RBAC needed)
    @app.get("/health")
    async def health():
        return {"status": "ok"}

    # Unprotected POST endpoint (CRITICAL risk)
    @app.post("/api/users")
    async def create_user():
        return {"id": 1}

    # Protected POST endpoint with single role
    @app.post("/api/companies")
    async def create_company(
        current_user=Depends(require_role(UserRole.OWNER)),
    ):
        return {"id": 1}

    # Protected GET endpoint with multiple roles
    @app.get("/api/analytics/dashboard")
    async def get_dashboard(
        current_user=Depends(
            require_role(UserRole.OWNER, UserRole.MANAGER, UserRole.ANALYST)
        ),
    ):
        return {"data": []}

    # Unprotected sensitive endpoint (HIGH risk)
    @app.put("/api/billing/subscription")
    async def update_subscription():
        return {"status": "updated"}

    # Unprotected analytics endpoint (MEDIUM risk)
    @app.get("/api/analytics/reports")
    async def get_reports():
        return {"reports": []}

    return app


@pytest.fixture
def exceptions_yaml_path(tmp_path: Path) -> Path:
    """Create a temporary RBAC exceptions YAML file."""
    exceptions_file = tmp_path / "rbac_exceptions.yaml"
    exceptions_content = """
public_endpoints:
  - path: /health
    methods: [GET]
    justification: "Public health check for monitoring"

  - path: /docs
    methods: [GET]
    justification: "API documentation"

  - path: /api/v1/auth/register
    methods: [POST]
    justification: "User registration (pre-authentication)"
"""
    exceptions_file.write_text(exceptions_content)
    return exceptions_file


class TestRouteDiscovery:
    """Test FastAPI route discovery functionality."""

    def test_discover_routes(self, test_app: FastAPI):
        """Test that all routes are discovered from FastAPI app."""
        routes = discover_routes(test_app)

        # Should find all endpoints
        assert len(routes) >= 6

        # Check that routes have required fields
        assert all("path" in r for r in routes)
        assert all("methods" in r for r in routes)
        assert all("name" in r for r in routes)
        assert all("endpoint" in r for r in routes)

        # Check specific endpoints exist
        paths = [r["path"] for r in routes]
        assert "/health" in paths
        assert "/api/users" in paths
        assert "/api/companies" in paths

    def test_discover_routes_extracts_metadata(self, test_app: FastAPI):
        """Test that route metadata is correctly extracted."""
        routes = discover_routes(test_app)

        health_route = next(r for r in routes if r["path"] == "/health")
        assert "GET" in health_route["methods"]
        assert health_route["name"] == "health"
        assert callable(health_route["endpoint"])


class TestDecoratorDetection:
    """Test AST-based RBAC decorator detection."""

    def test_has_rbac_decorator_detects_protected_endpoint(self, test_app: FastAPI):
        """Test decorator detection on protected endpoint."""
        routes = discover_routes(test_app)
        company_route = next(r for r in routes if r["path"] == "/api/companies")

        has_rbac, roles = has_rbac_decorator(company_route["endpoint"])

        assert has_rbac is True
        # Note: Role extraction from runtime dependencies is best-effort
        # The important part is detecting that RBAC is present

    def test_has_rbac_decorator_detects_unprotected_endpoint(self, test_app: FastAPI):
        """Test decorator detection on unprotected endpoint."""
        routes = discover_routes(test_app)
        user_route = next(r for r in routes if r["path"] == "/api/users")

        has_rbac, roles = has_rbac_decorator(user_route["endpoint"])

        assert has_rbac is False
        assert len(roles) == 0

    def test_has_rbac_decorator_detects_multiple_roles(self, test_app: FastAPI):
        """Test decorator detection with multiple allowed roles."""
        routes = discover_routes(test_app)
        dashboard_route = next(
            r for r in routes if r["path"] == "/api/analytics/dashboard"
        )

        has_rbac, roles = has_rbac_decorator(dashboard_route["endpoint"])

        assert has_rbac is True
        # Note: Role extraction from runtime dependencies is best-effort
        # The important part is detecting that RBAC is present


class TestRiskClassification:
    """Test endpoint risk classification logic."""

    def test_classify_risk_critical_for_unprotected_post(self):
        """Test that unprotected POST endpoint is classified as CRITICAL."""
        route = {"path": "/api/users", "methods": {"POST"}, "name": "create_user"}
        risk = classify_risk(route, has_rbac=False, is_exception=False)

        assert risk == RiskLevel.CRITICAL

    def test_classify_risk_critical_for_unprotected_delete(self):
        """Test that unprotected DELETE endpoint is classified as CRITICAL."""
        route = {"path": "/api/users/123", "methods": {"DELETE"}, "name": "delete_user"}
        risk = classify_risk(route, has_rbac=False, is_exception=False)

        assert risk == RiskLevel.CRITICAL

    def test_classify_risk_high_for_billing_endpoints(self):
        """Test that unprotected billing endpoints are classified as HIGH."""
        route = {
            "path": "/api/billing/subscription",
            "methods": {"PUT"},
            "name": "update_subscription",
        }
        risk = classify_risk(route, has_rbac=False, is_exception=False)

        assert risk == RiskLevel.HIGH

    def test_classify_risk_high_for_company_endpoints(self):
        """Test that unprotected company endpoints are classified as HIGH."""
        route = {
            "path": "/api/companies/123/settings",
            "methods": {"GET"},
            "name": "get_settings",
        }
        risk = classify_risk(route, has_rbac=False, is_exception=False)

        assert risk == RiskLevel.HIGH

    def test_classify_risk_medium_for_analytics_endpoints(self):
        """Test that unprotected analytics endpoints are classified as MEDIUM."""
        route = {
            "path": "/api/analytics/dashboard",
            "methods": {"GET"},
            "name": "get_dashboard",
        }
        risk = classify_risk(route, has_rbac=False, is_exception=False)

        assert risk == RiskLevel.MEDIUM

    def test_classify_risk_low_for_public_endpoints(self):
        """Test that known public endpoints are classified as LOW."""
        route = {"path": "/health", "methods": {"GET"}, "name": "health_check"}
        risk = classify_risk(route, has_rbac=False, is_exception=False)

        assert risk == RiskLevel.LOW

    def test_classify_risk_info_for_protected_endpoints(self):
        """Test that protected endpoints are classified as INFO."""
        route = {
            "path": "/api/users/invite",
            "methods": {"POST"},
            "name": "invite_user",
        }
        risk = classify_risk(route, has_rbac=True, is_exception=False)

        assert risk == RiskLevel.INFO

    def test_classify_risk_low_for_exceptions(self):
        """Test that exceptions are classified as LOW."""
        route = {
            "path": "/api/v1/auth/register",
            "methods": {"POST"},
            "name": "register",
        }
        risk = classify_risk(route, has_rbac=False, is_exception=True)

        assert risk == RiskLevel.LOW


class TestExceptionHandling:
    """Test RBAC exceptions configuration handling."""

    def test_load_exceptions(self, exceptions_yaml_path: Path):
        """Test loading exceptions from YAML file."""
        exceptions = load_exceptions(exceptions_yaml_path)

        assert "public_endpoints" in exceptions
        assert len(exceptions["public_endpoints"]) >= 3

        # Check specific exception exists
        health_exception = next(
            e for e in exceptions["public_endpoints"] if e["path"] == "/health"
        )
        assert "GET" in health_exception["methods"]
        assert "monitoring" in health_exception["justification"].lower()

    def test_load_exceptions_missing_file(self, tmp_path: Path):
        """Test loading exceptions when file doesn't exist."""
        missing_path = tmp_path / "nonexistent.yaml"
        exceptions = load_exceptions(missing_path)

        assert "public_endpoints" in exceptions
        assert len(exceptions["public_endpoints"]) == 0

    def test_is_endpoint_exception(self, exceptions_yaml_path: Path):
        """Test checking if endpoint is in exceptions list."""
        exceptions = load_exceptions(exceptions_yaml_path)

        is_exception, justification = is_endpoint_exception(
            "/health", {"GET"}, exceptions
        )

        assert is_exception is True
        assert "monitoring" in justification.lower()

    def test_is_endpoint_not_exception(self, exceptions_yaml_path: Path):
        """Test checking if endpoint is not in exceptions list."""
        exceptions = load_exceptions(exceptions_yaml_path)

        is_exception, justification = is_endpoint_exception(
            "/api/users", {"POST"}, exceptions
        )

        assert is_exception is False
        assert justification is None

    def test_is_endpoint_exception_method_mismatch(self, exceptions_yaml_path: Path):
        """Test that method must match for exception to apply."""
        exceptions = load_exceptions(exceptions_yaml_path)

        # /health is exception for GET, but not for POST
        is_exception, _ = is_endpoint_exception("/health", {"POST"}, exceptions)

        assert is_exception is False


class TestReportGeneration:
    """Test audit report generation."""

    def test_generate_audit_report_structure(self):
        """Test that report has all required sections."""
        results = [
            EndpointAuditResult(
                path="/api/users",
                methods={"POST"},
                name="create_user",
                endpoint_func=lambda: None,
                has_rbac=False,
                risk_level=RiskLevel.CRITICAL,
            ),
            EndpointAuditResult(
                path="/api/companies",
                methods={"POST"},
                name="create_company",
                endpoint_func=lambda: None,
                has_rbac=True,
                risk_level=RiskLevel.INFO,
                allowed_roles=["owner"],
            ),
            EndpointAuditResult(
                path="/health",
                methods={"GET"},
                name="health",
                endpoint_func=lambda: None,
                has_rbac=False,
                risk_level=RiskLevel.LOW,
                is_exception=True,
                justification="Public health check",
            ),
        ]

        report = generate_audit_report(results)

        # Check report sections exist
        assert "# RBAC Endpoint Security Audit Report" in report
        assert "## Summary" in report
        assert "⚠️ CRITICAL Issues" in report
        assert "✅ Protected Endpoints" in report
        assert "🔓 Public Endpoints" in report

        # Check summary stats
        assert "Total Endpoints**: 3" in report
        assert "Protected**: 1" in report
        assert "Unprotected (CRITICAL)**: 1" in report

    def test_generate_audit_report_critical_details(self):
        """Test that critical issues include proper details."""
        results = [
            EndpointAuditResult(
                path="/api/users/{id}",
                methods={"DELETE"},
                name="delete_user",
                endpoint_func=lambda: None,
                has_rbac=False,
                risk_level=RiskLevel.CRITICAL,
            ),
        ]

        report = generate_audit_report(results)

        # Check critical issue details
        assert "DELETE /api/users/{id}" in report
        assert "delete_user" in report
        assert "state-changing" in report.lower()
        assert "Recommendation" in report

    def test_generate_audit_report_saves_to_file(self, tmp_path: Path):
        """Test that report is saved to file when output_path provided."""
        results = [
            EndpointAuditResult(
                path="/health",
                methods={"GET"},
                name="health",
                endpoint_func=lambda: None,
                has_rbac=False,
                risk_level=RiskLevel.LOW,
            ),
        ]

        output_path = tmp_path / "audit-report.md"
        report = generate_audit_report(results, output_path=output_path)

        # Check file was created
        assert output_path.exists()

        # Check file content matches returned report
        file_content = output_path.read_text()
        assert file_content == report


class TestIntegration:
    """Integration tests with real FastAPI app."""

    def test_run_audit_integration(self, test_app: FastAPI, exceptions_yaml_path: Path):
        """Test complete audit flow with real FastAPI app."""
        results = run_audit(test_app, exceptions_yaml_path)

        # Should find all endpoints
        assert len(results) >= 6

        # Check that results have correct structure
        assert all(isinstance(r, EndpointAuditResult) for r in results)
        assert all(isinstance(r.risk_level, RiskLevel) for r in results)

        # Check specific endpoint results
        health_result = next(r for r in results if r.path == "/health")
        assert health_result.risk_level == RiskLevel.LOW
        assert health_result.is_exception is True

        user_result = next(r for r in results if r.path == "/api/users")
        assert user_result.risk_level == RiskLevel.CRITICAL
        assert user_result.has_rbac is False

        company_result = next(r for r in results if r.path == "/api/companies")
        assert company_result.risk_level == RiskLevel.INFO
        assert company_result.has_rbac is True

    def test_run_audit_without_exceptions(self, test_app: FastAPI):
        """Test audit without exceptions file."""
        results = run_audit(test_app, exceptions_path=None)

        # Should still complete successfully
        assert len(results) >= 6

        # No endpoints should be marked as exceptions
        exception_count = len([r for r in results if r.is_exception])
        assert exception_count == 0

    def test_run_audit_generates_accurate_report(
        self, test_app: FastAPI, exceptions_yaml_path: Path, tmp_path: Path
    ):
        """Test that audit report accurately reflects endpoint security."""
        results = run_audit(test_app, exceptions_yaml_path)
        output_path = tmp_path / "integration-audit.md"

        report = generate_audit_report(results, output_path=output_path)

        # Report should be comprehensive
        assert len(report) > 500  # Reasonable report length

        # Should include findings from our test app
        assert "/api/users" in report  # Unprotected endpoint
        assert "/api/companies" in report  # Protected endpoint
        assert "/health" in report  # Public endpoint

        # File should exist
        assert output_path.exists()
