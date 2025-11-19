# Backend Installation Guide

This guide will help you set up the backend development environment on a new machine.

## Prerequisites

- Python 3.10 or higher (tested with Python 3.12.3)
- [uv](https://docs.astral.sh/uv/) - Python package and environment manager
- PostgreSQL (for local development) or Docker

## Quick Start

### Option 1: Using uv (Recommended)

1. **Install uv** (if not already installed):
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. **Navigate to backend directory**:
   ```bash
   cd backend
   ```

3. **Sync all dependencies** (creates virtual environment and installs packages):
   ```bash
   uv sync
   ```

4. **Activate the virtual environment**:
   ```bash
   source .venv/bin/activate
   ```

5. **Verify installation**:
   ```bash
   python -c "import fastapi; import sqlmodel; print('Installation successful!')"
   ```

### Option 2: Using pip and requirements.txt

If you prefer traditional pip or are deploying to a system without uv:

1. **Create virtual environment**:
   ```bash
   cd backend
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. **Install production dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Install development dependencies** (optional, for testing/linting):
   ```bash
   pip install -r requirements-dev.txt
   ```

## VSCode Setup

After installing dependencies, configure VSCode to use the correct Python interpreter:

1. Open Command Palette: `Ctrl+Shift+P` (Linux/Windows) or `Cmd+Shift+P` (Mac)
2. Type: `Python: Select Interpreter`
3. Choose: `./backend/.venv/bin/python`

This will resolve the "Package not installed" hints in your IDE.

## Updating Dependencies

### Adding a new dependency

1. Add the package to `pyproject.toml` under `[project.dependencies]`
2. Run `uv sync` to install
3. Regenerate requirements files:
   ```bash
   uv pip compile pyproject.toml -o requirements.txt
   uv pip compile pyproject.toml --all-extras -o requirements-dev.txt
   ```

### Updating existing packages

```bash
uv sync --upgrade
```

## Files Overview

- **pyproject.toml**: Main dependency specification (modern Python standard)
- **requirements.txt**: Production dependencies (auto-generated from pyproject.toml)
- **requirements-dev.txt**: All dependencies including dev tools (auto-generated)
- **.venv/**: Virtual environment directory (created by `uv sync`)

## Dependency Groups

### Production Dependencies
- FastAPI and web framework
- Database drivers (asyncpg, psycopg)
- Authentication (fastapi-users, pyjwt)
- Background tasks (celery, redis)
- Email (sendgrid, emails)
- And more...

### Development Dependencies
- pytest & pytest-asyncio: Testing framework
- pytest-cov: Test coverage
- mypy: Type checking
- ruff: Linting and formatting
- pre-commit: Git hooks

## Troubleshooting

### Issue: "Package X is not installed"

**Solution**: Make sure VSCode is using the correct Python interpreter:
- Check bottom-left of VSCode status bar
- Should show: `3.x.x ('.venv': venv)`
- If not, follow the "VSCode Setup" steps above

### Issue: `uv` command not found

**Solution**: Install uv:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Then restart your terminal or run:
```bash
source ~/.bashrc  # or ~/.zshrc
```

### Issue: Import errors when running tests

**Solution**: Ensure virtual environment is activated:
```bash
source .venv/bin/activate
```

### Issue: Dependencies are outdated

**Solution**: Update all dependencies:
```bash
uv sync --upgrade
```

Then regenerate requirements files:
```bash
uv pip compile pyproject.toml -o requirements.txt
uv pip compile pyproject.toml --all-extras -o requirements-dev.txt
```

## Running the Application

See [README.md](./README.md) for detailed instructions on:
- Running with Docker Compose
- Running tests
- Database migrations
- Development workflow

## CI/CD Notes

The generated `requirements.txt` and `requirements-dev.txt` files are version-locked for reproducible builds. They should be committed to git and used in CI/CD pipelines.

To update them after changing dependencies in `pyproject.toml`:
```bash
uv pip compile pyproject.toml -o requirements.txt
uv pip compile pyproject.toml --all-extras -o requirements-dev.txt
git add requirements*.txt
git commit -m "chore: update requirements files"
```
