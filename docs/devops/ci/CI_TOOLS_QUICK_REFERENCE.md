# CI Tools Quick Reference

One-page reference for local CI development tools.

## Installation

```bash
make setup-ci-tools
```

## actionlint - Syntax Validation

| Command | Description |
|---------|-------------|
| `actionlint` | Validate all workflows |
| `actionlint .github/workflows/backend-ci.yml` | Validate specific file |
| `actionlint -v` | Verbose output |
| `make ci-lint` | Makefile shortcut |

**Typical errors**:
- Missing `runs-on`
- Typos in action names
- Invalid YAML syntax
- Wrong expression syntax

## act - Local Workflow Execution

| Command | Description |
|---------|-------------|
| `act -l` | List all jobs |
| `act pull_request` | Run PR workflows |
| `act -j backend-tests` | Run specific job |
| `act -n` | Dry run (preview) |
| `act -v` | Verbose output |
| `make ci-test` | Makefile shortcut |

**Common options**:
```bash
-W .github/workflows/backend-ci.yml  # Specific workflow
-s SECRET_NAME=value                 # Pass secret
--secret-file=.secrets               # Load secrets from file
-P ubuntu-latest=catthehacker/ubuntu:act-latest  # Better Docker image
```

## Development Workflow

```bash
# 1. Validate syntax (< 5 sec)
make ci-lint

# 2. Preview execution (< 1 sec)
make ci-dry-run

# 3. Run locally (~ workflow duration)
make ci-test

# 4. Commit and push
git commit && git push
```

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `command not found` | Run `make setup-ci-tools` |
| `Docker daemon not running` | Start Docker: `systemctl start docker` (Linux) or open Docker Desktop (macOS) |
| `Permission denied` | Add user to docker group: `sudo usermod -aG docker $USER` |
| Workflow hangs | Kill container: `docker ps` then `docker kill <id>` |
| Out of disk space | Clean Docker: `docker system prune -a` |

## .actrc Configuration

Create `.actrc` in project root for persistent config:

```
-P ubuntu-latest=catthehacker/ubuntu:act-latest
--secret-file=.secrets
```

## Pre-commit Hook

```bash
#!/bin/bash
# .git/hooks/pre-commit
if git diff --cached --name-only | grep -q "^\.github/workflows/"; then
    actionlint || exit 1
fi
```

## Resources

- Full guide: [LOCAL_CI_DEVELOPMENT.md](./LOCAL_CI_DEVELOPMENT.md)
- Story context: [Story 3-0-1](../../sprint-artifacts/stories/3-0-1-fix-pytest-asyncio-event-loop-issues.md)
