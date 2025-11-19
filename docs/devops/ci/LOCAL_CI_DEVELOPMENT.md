# Local CI Development Guide

This guide explains how to validate and test GitHub Actions workflows locally before pushing to the repository.

## Table of Contents

- [Quick Start](#quick-start)
- [Tools](#tools)
- [actionlint - Syntax Validation](#actionlint---syntax-validation)
- [act - Local Workflow Execution](#act---local-workflow-execution)
- [Common Workflows](#common-workflows)
- [Troubleshooting](#troubleshooting)
- [Best Practices](#best-practices)

## Quick Start

```bash
# 1. Install CI development tools
make setup-ci-tools

# 2. Validate workflow syntax
make ci-lint

# 3. List available workflows
make ci-list

# 4. Run workflows locally (dry run first)
make ci-dry-run
make ci-test
```

## Tools

### actionlint

**Purpose**: Fast syntax validation for GitHub Actions workflows

**Features**:
- Validates YAML syntax
- Checks workflow structure
- Validates action versions
- Detects common errors (typos, invalid expressions, etc.)
- Runs in seconds

**Installation**: Automatically installed with `make setup-ci-tools`

### act

**Purpose**: Run GitHub Actions workflows locally in Docker containers

**Features**:
- Executes workflows without pushing to GitHub
- Supports secrets and environment variables
- Can run specific jobs or entire workflows
- Provides dry-run mode for preview

**Installation**: Automatically installed with `make setup-ci-tools`

**Requirements**: Docker must be installed and running

## actionlint - Syntax Validation

### Basic Usage

```bash
# Validate all workflows
actionlint

# Validate specific workflow
actionlint .github/workflows/backend-ci.yml

# Get detailed output
actionlint -verbose

# Output as JSON for tooling integration
actionlint -format '{{json .}}'
```

### Common Errors Detected

1. **Invalid syntax**:
   ```yaml
   # ❌ Wrong
   on: [push pull_request]

   # ✅ Correct
   on: [push, pull_request]
   ```

2. **Invalid expressions**:
   ```yaml
   # ❌ Wrong
   if: ${{ github.event.pull_request }}

   # ✅ Correct
   if: github.event.pull_request != null
   ```

3. **Typos in action names**:
   ```yaml
   # ❌ Wrong
   uses: actions/chekout@v4

   # ✅ Correct
   uses: actions/checkout@v4
   ```

4. **Missing required fields**:
   ```yaml
   # ❌ Wrong
   jobs:
     test:
       steps:
         - run: echo "Hello"

   # ✅ Correct
   jobs:
     test:
       runs-on: ubuntu-latest  # Required!
       steps:
         - run: echo "Hello"
   ```

### IDE Integration

#### VS Code

Install the [actionlint extension](https://marketplace.visualstudio.com/items?itemName=arahata.vscode-actionlint) for real-time validation:

```bash
code --install-extension arahata.vscode-actionlint
```

#### Pre-commit Hook

Add to `.git/hooks/pre-commit`:

```bash
#!/bin/bash
# Validate GitHub Actions workflows before commit

if ! command -v actionlint &> /dev/null; then
    echo "⚠️  actionlint not installed - skipping workflow validation"
    exit 0
fi

echo "🔍 Validating GitHub Actions workflows..."
if ! actionlint; then
    echo "❌ Workflow validation failed! Fix errors before committing."
    exit 1
fi

echo "✅ Workflows validated successfully"
```

## act - Local Workflow Execution

### Basic Usage

```bash
# List all workflows and jobs
act -l

# Run all workflows triggered by pull_request
act pull_request

# Run specific job
act -j backend-tests

# Dry run (show what would execute)
act -n

# Run with verbose output
act -v
```

### Advanced Usage

#### Run Specific Workflow File

```bash
# Run backend CI workflow
act pull_request -W .github/workflows/backend-ci.yml

# Run frontend CI workflow
act pull_request -W .github/workflows/frontend-ci.yml
```

#### Provide Secrets

```bash
# Single secret
act -s GITHUB_TOKEN=ghp_xxx

# Multiple secrets from file
cat > .secrets <<EOF
GITHUB_TOKEN=ghp_xxx
DATABASE_URL=postgresql://localhost/test
EOF

act --secret-file .secrets
```

**⚠️ Security**: Never commit the `.secrets` file! Add to `.gitignore`.

#### Use Custom Docker Images

By default, `act` uses minimal images. For better compatibility with GitHub Actions:

```bash
# Use medium-sized images (recommended)
act -P ubuntu-latest=catthehacker/ubuntu:act-latest

# Use full-sized images (slow but most compatible)
act -P ubuntu-latest=catthehacker/ubuntu:full-latest
```

Create `.actrc` in project root for persistent configuration:

```
-P ubuntu-latest=catthehacker/ubuntu:act-latest
--secret-file=.secrets
```

#### Run Specific Steps

```bash
# Skip certain steps
act -j backend-tests --skip-steps=cache

# Run only up to a certain step
act -j backend-tests --until="Run tests"
```

### Docker Configuration

`act` runs workflows in Docker containers. Ensure Docker is running:

```bash
# Check Docker status
docker ps

# Start Docker (if not running)
sudo systemctl start docker  # Linux
open -a Docker              # macOS
```

### Performance Tips

1. **Use image caching**: `act` caches Docker images for faster subsequent runs

2. **Run specific jobs**: Don't run entire workflow if testing single job
   ```bash
   act -j backend-tests  # Just backend tests
   ```

3. **Use dry run first**: Preview execution without running
   ```bash
   act -n
   ```

4. **Limit parallelism**: If resources are limited
   ```bash
   act --matrix=1  # Run matrix jobs sequentially
   ```

## Common Workflows

### Validate Before Commit

```bash
# Quick validation (< 5 seconds)
make ci-lint

# If validation passes, commit
git add .
git commit -m "feat: add new feature"
```

### Test Before Push

```bash
# 1. Validate syntax
make ci-lint

# 2. Preview what will run
make ci-dry-run

# 3. Run workflows locally
make ci-test

# 4. If all passes, push
git push origin feature-branch
```

### Debug Failing CI

```bash
# 1. List jobs to find failing one
make ci-list

# 2. Run specific failing job
act -j backend-tests -v

# 3. Check logs for errors

# 4. Fix and test again
act -j backend-tests
```

### Develop New Workflow

```bash
# 1. Create workflow file
vim .github/workflows/new-workflow.yml

# 2. Validate syntax
actionlint .github/workflows/new-workflow.yml

# 3. Test locally (dry run)
act -W .github/workflows/new-workflow.yml -n

# 4. Test locally (actual run)
act -W .github/workflows/new-workflow.yml

# 5. Commit when working
git add .github/workflows/new-workflow.yml
git commit -m "ci: add new workflow"
```

## Troubleshooting

### actionlint Errors

**Problem**: `actionlint: command not found`

**Solution**:
```bash
make setup-ci-tools
# Or manually:
# Linux: curl -sL https://github.com/rhysd/actionlint/releases/latest/download/actionlint_linux_amd64.tar.gz | tar xz
# macOS: brew install actionlint
```

---

**Problem**: False positive errors

**Solution**: Add inline comments to suppress:
```yaml
# actionlint: ignore[shell-check]
- run: echo $VAR  # SC2086: Double quote to prevent globbing
```

### act Errors

**Problem**: `Cannot connect to Docker daemon`

**Solution**:
```bash
# Linux
sudo systemctl start docker
sudo usermod -aG docker $USER  # Add user to docker group
newgrp docker                   # Apply group change

# macOS
open -a Docker
```

---

**Problem**: `Error: unknown flag: --secret-file`

**Solution**: Update act to latest version:
```bash
# Run setup again
make setup-ci-tools
```

---

**Problem**: Workflow runs but fails with "command not found"

**Solution**: The default Docker image is minimal. Use fuller image:
```bash
# Create .actrc in project root
echo '-P ubuntu-latest=catthehacker/ubuntu:act-latest' > .actrc

# Run again
act pull_request
```

---

**Problem**: Out of disk space

**Solution**: Clean up Docker:
```bash
# Remove old containers/images
docker system prune -a

# Check disk usage
docker system df
```

---

**Problem**: Workflow hangs or takes forever

**Solution**:
1. Check if step is waiting for input
2. Use `-v` flag to see detailed output
3. Kill and restart:
   ```bash
   # Find container
   docker ps

   # Kill it
   docker kill <container-id>

   # Run with verbose mode
   act -v -j backend-tests
   ```

## Best Practices

### 1. Always Validate Before Committing

Add to your Git workflow:
```bash
# .git/hooks/pre-commit
#!/bin/bash
if git diff --cached --name-only | grep -q "^\.github/workflows/"; then
    make ci-lint || exit 1
fi
```

### 2. Test Critical Workflows Locally

Before pushing changes that affect CI:
```bash
# Test the exact workflow that will run
act pull_request -W .github/workflows/backend-ci.yml
```

### 3. Use Dry Run for Quick Feedback

```bash
# See what would run without executing (< 1 second)
act -n
```

### 4. Keep act Configuration in .actrc

```bash
# .actrc
-P ubuntu-latest=catthehacker/ubuntu:act-latest
-P macos-latest=catthehacker/ubuntu:act-latest
--secret-file=.secrets
--verbose
```

### 5. Document Workflow Changes

When modifying workflows, document why:
```yaml
# .github/workflows/backend-ci.yml
name: Backend CI

# Changed timeout from 30m to 45m due to slow database migrations
# See: Story 3-0-1, PR #123
on:
  pull_request:
jobs:
  test:
    timeout-minutes: 45  # Increased from 30
```

### 6. Use Matrix Strategy for Multiple Environments

```yaml
jobs:
  test:
    strategy:
      matrix:
        python-version: ['3.10', '3.11', '3.12']
    steps:
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}
```

Test locally:
```bash
# Run all matrix combinations
act -j test

# Run specific matrix value
act -j test --matrix python-version:3.12
```

### 7. Cache Dependencies

```yaml
- uses: actions/cache@v4
  with:
    path: ~/.cache/pip
    key: ${{ runner.os }}-pip-${{ hashFiles('**/requirements.txt') }}
```

Skip cache in local testing:
```bash
act --skip-steps=cache
```

## Integration with Development Workflow

### Recommended Development Flow

```
1. Make code changes
2. Run unit tests locally: make test-backend
3. Validate CI syntax: make ci-lint
4. Preview CI execution: make ci-dry-run
5. (Optional) Run CI locally: make ci-test
6. Commit and push
7. Monitor GitHub Actions run
```

### When to Run Locally vs Push

**Run locally when**:
- Developing new workflow
- Workflow is complex/slow (> 5 minutes)
- Debugging CI failures
- Testing changes to CI configuration

**Push directly when**:
- Simple code changes with no CI modifications
- CI is fast (< 2 minutes)
- Confident in changes (validated with actionlint)

## Additional Resources

- [actionlint Documentation](https://github.com/rhysd/actionlint)
- [act Documentation](https://github.com/nektos/act)
- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [Story 3-0-1 Documentation](../../sprint-artifacts/stories/3-0-1-fix-pytest-asyncio-event-loop-issues.md)
