"""CLI interface for RBAC security audit tool.

This module provides a command-line interface for running RBAC security audits
manually or in CI/CD pipelines.

Usage:
    python -m app.security.rbac_audit_cli [OPTIONS]

Examples:
    # Run audit and save report
    python -m app.security.rbac_audit_cli --output security-audit-report.md

    # Run audit in blocking mode (fail on critical issues)
    python -m app.security.rbac_audit_cli --fail-on-critical

    # Run audit with verbose output
    python -m app.security.rbac_audit_cli --verbose
"""

import sys
from pathlib import Path

try:
    import typer
except ImportError:
    print("Error: typer not installed. Please run: pip install typer")
    sys.exit(1)

from app.main import app as fastapi_app
from app.security.rbac_audit import RiskLevel, generate_audit_report, run_audit

cli = typer.Typer(help="RBAC Endpoint Security Audit Tool")


@cli.command()
def audit(
    output: Path | None = typer.Option(
        None,
        "--output",
        "-o",
        help="Path to save the audit report (default: print to stdout)",
    ),
    fail_on_critical: bool = typer.Option(
        False,
        "--fail-on-critical",
        help="Exit with code 1 if CRITICAL or HIGH risk issues found (for CI/CD blocking)",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Print detailed audit progress information",
    ),
    exceptions_file: Path | None = typer.Option(
        None,
        "--exceptions",
        "-e",
        help="Path to RBAC exceptions YAML file (default: app/security/rbac_exceptions.yaml)",
    ),
):
    """Run RBAC security audit on all FastAPI endpoints.

    This tool scans all API endpoints and identifies:
    - Protected endpoints with @require_role decorators
    - Unprotected endpoints without RBAC protection
    - Risk levels for each endpoint (CRITICAL, HIGH, MEDIUM, LOW)
    """
    # Determine exceptions file path
    if exceptions_file is None:
        exceptions_file = Path(__file__).parent / "rbac_exceptions.yaml"

    if verbose:
        typer.echo("🔍 Starting RBAC security audit...")
        typer.echo(f"📁 Exceptions file: {exceptions_file}")

    # Run the audit
    try:
        results = run_audit(fastapi_app, exceptions_file)
    except Exception as e:
        typer.echo(f"❌ Error running audit: {e}", err=True)
        raise typer.Exit(code=1)

    if verbose:
        typer.echo(f"✅ Scanned {len(results)} endpoints")

    # Generate report
    report = generate_audit_report(results, output_path=output)

    # Print report to stdout if no output file specified
    if output is None:
        typer.echo(report)
    else:
        typer.echo(f"📝 Report saved to: {output}")

    # Count issues by severity
    critical_count = len([r for r in results if r.risk_level == RiskLevel.CRITICAL])
    high_count = len([r for r in results if r.risk_level == RiskLevel.HIGH])
    medium_count = len([r for r in results if r.risk_level == RiskLevel.MEDIUM])
    protected_count = len([r for r in results if r.risk_level == RiskLevel.INFO])

    # Print summary
    if verbose or fail_on_critical:
        typer.echo("\n" + "=" * 60)
        typer.echo("📊 Audit Summary")
        typer.echo("=" * 60)
        typer.echo(f"✅ Protected endpoints: {protected_count}")
        typer.echo(f"⚠️  CRITICAL issues: {critical_count}")
        typer.echo(f"🟠 HIGH issues: {high_count}")
        typer.echo(f"🟡 MEDIUM issues: {medium_count}")
        typer.echo("=" * 60)

    # Handle fail-on-critical mode
    if fail_on_critical:
        if critical_count > 0 or high_count > 0:
            typer.echo(
                f"\n❌ AUDIT FAILED: Found {critical_count} CRITICAL and {high_count} HIGH risk issues",
                err=True,
            )
            typer.echo(
                "   Fix these security issues before merging to production.",
                err=True,
            )
            raise typer.Exit(code=1)
        else:
            typer.echo("\n✅ AUDIT PASSED: No critical security issues found")
            raise typer.Exit(code=0)

    # Normal exit (success)
    raise typer.Exit(code=0)


def main():
    """Main entry point for CLI"""
    cli()


if __name__ == "__main__":
    main()
