.PHONY: help setup-ci-tools ci-lint ci-test ci-list ci-dry-run test-backend clean

# Default target
help:
	@echo "Available targets:"
	@echo "  make setup-ci-tools   Install actionlint and act for local CI development"
	@echo "  make ci-lint          Validate GitHub Actions workflow syntax"
	@echo "  make ci-test          Run GitHub Actions workflows locally"
	@echo "  make ci-list          List all GitHub Actions jobs"
	@echo "  make ci-dry-run       Show what workflows would run (dry run)"
	@echo "  make test-backend     Run backend tests"
	@echo "  make clean            Remove temporary files"

# Setup CI development tools
setup-ci-tools:
	@echo "🔧 Setting up CI development tools..."
	@./scripts/setup-ci-tools.sh

# Validate GitHub Actions workflow syntax with actionlint
ci-lint:
	@echo "🔍 Validating GitHub Actions workflows..."
	@if command -v actionlint >/dev/null 2>&1; then \
		actionlint; \
	else \
		echo "❌ actionlint not installed. Run 'make setup-ci-tools' first."; \
		exit 1; \
	fi

# Run GitHub Actions workflows locally with act
ci-test:
	@echo "🧪 Running GitHub Actions workflows locally..."
	@if command -v act >/dev/null 2>&1; then \
		act pull_request; \
	else \
		echo "❌ act not installed. Run 'make setup-ci-tools' first."; \
		exit 1; \
	fi

# List all GitHub Actions jobs
ci-list:
	@if command -v act >/dev/null 2>&1; then \
		act -l; \
	else \
		echo "❌ act not installed. Run 'make setup-ci-tools' first."; \
		exit 1; \
	fi

# Dry run - show what would execute
ci-dry-run:
	@if command -v act >/dev/null 2>&1; then \
		act pull_request -n; \
	else \
		echo "❌ act not installed. Run 'make setup-ci-tools' first."; \
		exit 1; \
	fi

# Run backend tests
test-backend:
	@echo "🧪 Running backend tests..."
	@cd backend && .venv/bin/python -m pytest tests/ -v

# Clean temporary files
clean:
	@echo "🧹 Cleaning temporary files..."
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@echo "✅ Clean complete"
