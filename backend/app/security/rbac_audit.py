"""RBAC Endpoint Security Audit Tool

This module provides automated security auditing for FastAPI endpoints,
ensuring all sensitive operations are protected with proper role-based access control.

Prevention strategy for Critical Failure Mode #3: RBAC gaps leading to privilege escalation.
"""

import ast
import inspect
import textwrap
from collections.abc import Callable
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any

import yaml
from fastapi import FastAPI
from fastapi.routing import APIRoute


class RiskLevel(str, Enum):
    """Risk classification for endpoint security assessment"""

    CRITICAL = "critical"  # State-changing operations without RBAC
    HIGH = "high"  # Sensitive company/billing endpoints without RBAC
    MEDIUM = "medium"  # Analytics/data endpoints without RBAC
    LOW = "low"  # Public endpoints (expected to be unprotected)
    INFO = "info"  # Protected endpoints (properly secured)


class EndpointAuditResult:
    """Result of auditing a single endpoint"""

    def __init__(
        self,
        path: str,
        methods: set[str],
        name: str,
        endpoint_func: Callable,
        has_rbac: bool,
        risk_level: RiskLevel,
        allowed_roles: list[str] | None = None,
        is_exception: bool = False,
        justification: str | None = None,
    ):
        self.path = path
        self.methods = methods
        self.name = name
        self.endpoint_func = endpoint_func
        self.has_rbac = has_rbac
        self.risk_level = risk_level
        self.allowed_roles = allowed_roles or []
        self.is_exception = is_exception
        self.justification = justification


def discover_routes(app: FastAPI) -> list[dict[str, Any]]:
    """Extract all API routes from FastAPI application.

    Args:
        app: FastAPI application instance

    Returns:
        List of route dictionaries with path, methods, name, and endpoint function
    """
    routes = []
    for route in app.routes:
        if isinstance(route, APIRoute):
            routes.append(
                {
                    "path": route.path,
                    "methods": route.methods,
                    "name": route.name,
                    "endpoint": route.endpoint,
                }
            )
    return routes


def has_rbac_decorator(endpoint_func: Callable) -> tuple[bool, list[str]]:
    """Check if endpoint function has @require_role decorator or RBAC dependency.

    Uses two approaches:
    1. Runtime signature inspection (for test functions and runtime detection)
    2. AST parsing of source code (for static analysis)

    Args:
        endpoint_func: The endpoint function to analyze

    Returns:
        Tuple of (has_rbac: bool, allowed_roles: list[str])
    """
    # First try runtime signature inspection (works with test fixtures)
    try:
        sig = inspect.signature(endpoint_func)
        for param in sig.parameters.values():
            if param.default != inspect.Parameter.empty:
                # Check if default is a Depends() call
                default_str = str(type(param.default))
                if "Depends" in default_str or "require_role" in str(param.default):
                    # This is a dependency - try to detect require_role
                    # For actual runtime Depends objects, check the callable
                    if hasattr(param.default, "dependency"):
                        dep = param.default.dependency
                        if callable(dep):
                            # Check if the dependency is wrapping require_role
                            dep_str = str(dep)
                            if "require_role" in dep_str or "role_checker" in dep_str:
                                # It's an RBAC dependency
                                return True, []
    except (ValueError, TypeError):
        pass

    # Fallback to AST parsing for source code analysis
    try:
        source = inspect.getsource(endpoint_func)
        # Dedent source to handle indented function definitions
        source = textwrap.dedent(source)
        tree = ast.parse(source)
    except (OSError, TypeError, IndentationError):
        # Can't get source (built-in or C function) or parse error
        return False, []

    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            # Check decorators for @require_role
            for decorator in node.decorator_list:
                if _is_require_role_decorator(decorator):
                    roles = _extract_roles_from_decorator(decorator)
                    return True, roles

            # Check function parameters for dependencies=[Depends(require_role(...))]
            # First check annotations
            for arg in node.args.args:
                if arg.annotation and isinstance(arg.annotation, ast.Subscript):
                    # Check if this is a Depends(...) annotation
                    if _has_require_role_in_depends(arg.annotation):
                        # Extract roles from Depends(require_role(...))
                        roles = _extract_roles_from_depends(arg.annotation)
                        return True, roles

            # Then check default parameter values: current_user=Depends(require_role(...))
            for default in node.args.defaults:
                if _is_depends_with_require_role(default):
                    roles = _extract_roles_from_depends_call(default)
                    return True, roles

    return False, []


def _is_require_role_decorator(decorator: ast.expr) -> bool:
    """Check if a decorator is a require_role call"""
    if isinstance(decorator, ast.Call):
        if isinstance(decorator.func, ast.Name) and decorator.func.id == "require_role":
            return True
        if (
            isinstance(decorator.func, ast.Attribute)
            and decorator.func.attr == "require_role"
        ):
            return True
    return False


def _extract_roles_from_decorator(decorator: ast.Call) -> list[str]:
    """Extract role arguments from @require_role(...) decorator"""
    roles = []
    for arg in decorator.args:
        if isinstance(arg, ast.Attribute):
            # UserRole.OWNER format
            roles.append(arg.attr.lower())
        elif isinstance(arg, ast.Name):
            # Direct role reference
            roles.append(arg.id.lower())
    return roles


def _has_require_role_in_depends(annotation: ast.Subscript) -> bool:
    """Check if Depends() annotation contains require_role"""
    if isinstance(annotation.value, ast.Name) and annotation.value.id == "Depends":
        # Check if the argument to Depends is require_role
        if isinstance(annotation.slice, ast.Call):
            call = annotation.slice
            if isinstance(call.func, ast.Name) and call.func.id == "require_role":
                return True
    return False


def _extract_roles_from_depends(annotation: ast.Subscript) -> list[str]:
    """Extract roles from Depends(require_role(...)) annotation"""
    if isinstance(annotation.slice, ast.Call):
        return _extract_roles_from_decorator(annotation.slice)
    return []


def _is_depends_with_require_role(default: ast.expr) -> bool:
    """Check if default parameter is Depends(require_role(...))"""
    if isinstance(default, ast.Call):
        # Check if it's a Depends() call
        if isinstance(default.func, ast.Name) and default.func.id == "Depends":
            # Check if the argument is require_role(...)
            if default.args and isinstance(default.args[0], ast.Call):
                call = default.args[0]
                if isinstance(call.func, ast.Name) and call.func.id == "require_role":
                    return True
    return False


def _extract_roles_from_depends_call(default: ast.Call) -> list[str]:
    """Extract roles from Depends(require_role(...)) default parameter"""
    if default.args and isinstance(default.args[0], ast.Call):
        return _extract_roles_from_decorator(default.args[0])
    return []


def load_exceptions(exceptions_path: Path) -> dict[str, list[dict[str, Any]]]:
    """Load RBAC exceptions configuration from YAML file.

    Args:
        exceptions_path: Path to rbac_exceptions.yaml

    Returns:
        Dictionary with 'public_endpoints' list of exception definitions
    """
    if not exceptions_path.exists():
        return {"public_endpoints": []}

    with open(exceptions_path) as f:
        data = yaml.safe_load(f)
        return data or {"public_endpoints": []}


def is_endpoint_exception(
    path: str, methods: set[str], exceptions: dict[str, list[dict[str, Any]]]
) -> tuple[bool, str | None]:
    """Check if endpoint is in exceptions list.

    Args:
        path: Endpoint path
        methods: HTTP methods for endpoint
        exceptions: Loaded exceptions configuration

    Returns:
        Tuple of (is_exception: bool, justification: Optional[str])
    """
    public_endpoints = exceptions.get("public_endpoints", [])

    for exception in public_endpoints:
        if exception["path"] == path:
            # Check if any method matches
            exception_methods = {m.upper() for m in exception.get("methods", [])}
            if methods.intersection(exception_methods):
                return True, exception.get("justification")

    return False, None


def classify_risk(
    route: dict[str, Any], has_rbac: bool, is_exception: bool
) -> RiskLevel:
    """Determine risk level for an endpoint.

    Risk Classification:
    - CRITICAL: State-changing operations (POST, PUT, DELETE, PATCH) without RBAC
    - HIGH: Company/billing/user management endpoints without RBAC
    - MEDIUM: Analytics/data endpoints without RBAC, or GET requests to sensitive data
    - LOW: Public endpoints (health checks, docs, authentication endpoints)
    - INFO: Properly protected endpoints with RBAC decorators

    Args:
        route: Route dictionary with path, methods, name
        has_rbac: Whether endpoint has RBAC protection
        is_exception: Whether endpoint is documented as intentionally public

    Returns:
        RiskLevel enum value
    """
    if is_exception:
        return RiskLevel.LOW

    if has_rbac:
        return RiskLevel.INFO

    path = route["path"]
    methods = route["methods"]

    # Sensitive management endpoints = HIGH (check before CRITICAL to prioritize)
    high_risk_patterns = [
        "/companies",
        "/billing",
        "/users/invite",
        "/users/{id}/role",
        "/users/{user_id}",
        "/subscription",
    ]
    if any(pattern in path for pattern in high_risk_patterns):
        return RiskLevel.HIGH

    # State-changing operations without RBAC = CRITICAL
    state_changing_methods = {"POST", "PUT", "DELETE", "PATCH"}
    if methods.intersection(state_changing_methods):
        return RiskLevel.CRITICAL

    # Analytics and data endpoints = MEDIUM
    medium_risk_patterns = ["/analytics", "/dashboard", "/reports", "/data"]
    if any(pattern in path for pattern in medium_risk_patterns):
        return RiskLevel.MEDIUM

    # Known public endpoints = LOW
    public_paths = [
        "/health",
        "/docs",
        "/openapi.json",
        "/redoc",
        "/api/v1/auth/register",
        "/api/v1/auth/login",
        "/api/v1/auth/forgot-password",
        "/api/v1/auth/reset-password",
        "/api/v1/auth/verify-email",
    ]
    if path in public_paths:
        return RiskLevel.LOW

    # Default to MEDIUM for unknown unprotected endpoints
    return RiskLevel.MEDIUM


def generate_audit_report(
    results: list[EndpointAuditResult], output_path: Path | None = None
) -> str:
    """Generate markdown audit report from audit results.

    Args:
        results: List of endpoint audit results
        output_path: Optional path to save report to disk

    Returns:
        Generated markdown report as string
    """
    report_lines = [
        "# RBAC Endpoint Security Audit Report",
        "",
        f"**Generated:** {datetime.now(UTC).strftime('%Y-%m-%d %H:%M:%S UTC')}",
        "",
    ]

    # Summary section
    total = len(results)
    protected = len([r for r in results if r.risk_level == RiskLevel.INFO])
    critical = len([r for r in results if r.risk_level == RiskLevel.CRITICAL])
    high = len([r for r in results if r.risk_level == RiskLevel.HIGH])
    medium = len([r for r in results if r.risk_level == RiskLevel.MEDIUM])
    _low = len(
        [r for r in results if r.risk_level == RiskLevel.LOW]
    )  # Reserved for future use
    excluded = len([r for r in results if r.is_exception])

    report_lines.extend(
        [
            "## Summary",
            "",
            f"- **Total Endpoints**: {total}",
            f"- **Protected**: {protected}",
            f"- **Unprotected (CRITICAL)**: {critical}",
            f"- **Unprotected (HIGH)**: {high}",
            f"- **Unprotected (MEDIUM)**: {medium}",
            f"- **Public/Excluded**: {excluded}",
            "",
        ]
    )

    # Critical Issues section
    critical_results = [r for r in results if r.risk_level == RiskLevel.CRITICAL]
    if critical_results:
        report_lines.extend(
            [
                "## ⚠️ CRITICAL Issues (Missing RBAC on State-Changing Endpoints)",
                "",
            ]
        )
        for result in critical_results:
            methods_str = ", ".join(sorted(result.methods))
            report_lines.extend(
                [
                    f"### `{methods_str} {result.path}`",
                    f"- **Function**: `{result.name}`",
                    "- **Risk**: Any authenticated user can perform state-changing operations",
                    "- **Recommendation**: Add `@require_role(UserRole.OWNER)` or appropriate roles",
                    "",
                ]
            )

    # High Risk Issues section
    high_results = [r for r in results if r.risk_level == RiskLevel.HIGH]
    if high_results:
        report_lines.extend(["## 🟠 HIGH Risk Issues", ""])
        for result in high_results:
            methods_str = ", ".join(sorted(result.methods))
            report_lines.extend(
                [
                    f"### `{methods_str} {result.path}`",
                    f"- **Function**: `{result.name}`",
                    "- **Risk**: Sensitive management endpoint accessible to all authenticated users",
                    "- **Recommendation**: Add `@require_role(UserRole.OWNER)` or appropriate roles",
                    "",
                ]
            )

    # Medium Risk Issues section
    medium_results = [r for r in results if r.risk_level == RiskLevel.MEDIUM]
    if medium_results:
        report_lines.extend(["## 🟡 MEDIUM Risk Issues", ""])
        for result in medium_results:
            methods_str = ", ".join(sorted(result.methods))
            report_lines.extend(
                [
                    f"### `{methods_str} {result.path}`",
                    f"- **Function**: `{result.name}`",
                    "- **Risk**: Data endpoint without role restrictions",
                    "- **Recommendation**: Add `@require_role(...)` with appropriate roles",
                    "",
                ]
            )

    # Protected Endpoints section
    protected_results = [r for r in results if r.risk_level == RiskLevel.INFO]
    if protected_results:
        report_lines.extend(["## ✅ Protected Endpoints (Properly Secured)", ""])
        for result in protected_results:
            methods_str = ", ".join(sorted(result.methods))
            roles_str = (
                ", ".join(result.allowed_roles) if result.allowed_roles else "detected"
            )
            report_lines.extend(
                [
                    f"- `{methods_str} {result.path}` - `{result.name}`",
                    f"  - **Roles Allowed**: [{roles_str}]",
                ]
            )
        report_lines.append("")

    # Public Endpoints section
    low_results = [r for r in results if r.risk_level == RiskLevel.LOW]
    if low_results:
        report_lines.extend(["## 🔓 Public Endpoints (Intentionally Unprotected)", ""])
        for result in low_results:
            methods_str = ", ".join(sorted(result.methods))
            justification = result.justification or "Public endpoint"
            report_lines.extend(
                [
                    f"- `{methods_str} {result.path}` - `{result.name}`",
                    f"  - **Justification**: {justification}",
                ]
            )
        report_lines.append("")

    report = "\n".join(report_lines)

    # Save to file if path provided
    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w") as f:
            f.write(report)

    return report


def run_audit(
    app: FastAPI, exceptions_path: Path | None = None
) -> list[EndpointAuditResult]:
    """Run complete RBAC security audit on FastAPI application.

    Args:
        app: FastAPI application instance
        exceptions_path: Optional path to rbac_exceptions.yaml

    Returns:
        List of EndpointAuditResult objects
    """
    # Load exceptions
    exceptions = {}
    if exceptions_path:
        exceptions = load_exceptions(exceptions_path)

    # Discover all routes
    routes = discover_routes(app)

    # Audit each route
    results = []
    for route in routes:
        # Check for RBAC decorator
        has_rbac, allowed_roles = has_rbac_decorator(route["endpoint"])

        # Check if exception
        is_exception, justification = is_endpoint_exception(
            route["path"], route["methods"], exceptions
        )

        # Classify risk
        risk_level = classify_risk(route, has_rbac, is_exception)

        # Create result
        result = EndpointAuditResult(
            path=route["path"],
            methods=route["methods"],
            name=route["name"],
            endpoint_func=route["endpoint"],
            has_rbac=has_rbac,
            risk_level=risk_level,
            allowed_roles=allowed_roles,
            is_exception=is_exception,
            justification=justification,
        )
        results.append(result)

    return results
