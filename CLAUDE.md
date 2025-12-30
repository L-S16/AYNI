# Claude Code Setup Guide

This guide explains how to set up Claude Code (the VS Code extension) to work with this repository and the BMAD framework.

## Prerequisites

- VS Code installed
- Git installed
- Repository cloned locally

## Quick Start

### 1. Install Claude Code Extension

1. Open VS Code
2. Go to Extensions (Ctrl+Shift+X)
3. Search for "Claude Code" by Anthropic
4. Click Install
5. Restart VS Code if prompted

### 2. Authenticate

1. Open Command Palette (Ctrl+Shift+P)
2. Type "Claude: Sign In"
3. Follow the authentication flow

### 3. Clone This Repository

```bash
git clone https://github.com/Brownbull/ayni.git
cd ayni
```

### 4. Open in VS Code

```bash
code .
```

Claude Code will automatically detect the `.claude/` configuration folder and load all skills/commands.

## BMAD Framework Commands

This project uses the **BMAD (Build, Manage, Architect, Develop)** framework for structured AI-assisted development. All BMAD commands are available as slash commands in Claude Code.

### Available Command Categories

#### Core Workflows
- `/bmad:core:workflows:brainstorming` - Creative ideation sessions
- `/bmad:core:workflows:party-mode` - Multi-agent collaboration

#### BMM (BMAD Method) Workflows
- `/bmad:bmm:workflows:create-story` - Create user stories from epics
- `/bmad:bmm:workflows:dev-story` - Develop a story (implementation)
- `/bmad:bmm:workflows:code-review` - Adversarial code review
- `/bmad:bmm:workflows:sprint-planning` - Plan sprint work
- `/bmad:bmm:workflows:retrospective` - Run retrospectives

#### Atlas-Enhanced Workflows (Recommended)
- `/bmad:bmm:workflows:atlas-dev-story` - Story implementation with pattern guidance
- `/bmad:bmm:workflows:atlas-code-review` - Review with architectural validation
- `/bmad:bmm:workflows:atlas-deploy-story` - Deployment with memory capture
- `/bmad:bmm:workflows:atlas-sprint-status` - Status with risk analysis

### Quick Command Reference

| Task | Command |
|------|---------|
| Start developing a story | `/bmad:bmm:workflows:dev-story <story-id>` |
| Review completed code | `/bmad:bmm:workflows:atlas-code-review <story-id>` |
| Deploy finished story | `/bmad:bmm:workflows:atlas-deploy-story <story-id>` |
| Check sprint progress | `/bmad:bmm:workflows:atlas-sprint-status` |
| Create new story | `/bmad:bmm:workflows:create-story` |

## Project Structure for Claude Code

```
ayni/
├── .claude/                  # Claude Code configuration
│   ├── commands/             # Slash commands (auto-loaded)
│   │   └── bmad/            # BMAD framework commands
│   ├── hooks/               # Pre/post tool hooks
│   └── settings.json        # Claude Code settings
├── _bmad/                   # BMAD framework core
│   ├── agents/              # Agent definitions
│   │   └── atlas/          # Atlas memory system
│   ├── bmb/                 # BMAD Builder module
│   ├── bmm/                 # BMAD Method module
│   ├── cis/                 # Creative Innovation Suite
│   └── core/                # Core workflows and tools
├── backend/                 # FastAPI backend
├── frontend/                # React frontend
└── docs/                    # Project documentation
    └── sprint-artifacts/    # Stories, epics, tech specs
```

## Atlas Memory System

This project uses **Atlas**, an intelligent memory sidecar that maintains project context across sessions.

### Atlas Knowledge Fragments

Located in `_bmad/agents/atlas/atlas-sidecar/knowledge/`:

| Fragment | Purpose |
|----------|---------|
| 01-purpose.md | Project mission and goals |
| 02-features.md | Feature status and roadmap |
| 03-personas.md | User personas |
| 04-architecture.md | Technical architecture |
| 05-testing.md | Testing strategies |
| 06-lessons.md | Historical lessons learned |
| 07-process.md | Development process |
| 08-workflow-chains.md | User journey mappings |
| 09-sync-history.md | Knowledge sync tracking |

### Benefits of Atlas

- **Pattern Validation**: Checks implementation against architectural decisions
- **Historical Lessons**: Prevents repeating past mistakes
- **Workflow Chains**: Understands feature impacts
- **Memory Feeding**: Captures lessons for future sessions

## MCP Servers Configuration

This project uses several MCP (Model Context Protocol) servers for extended capabilities. The configuration is in `.mcp.json`.

### Configured Servers

1. **GitHub MCP** - Repository operations
2. **Chrome DevTools** - Browser automation
3. **Vercel** - Deployment management
4. **Render** - Backend deployment
5. **Railway** - Database and services

### Viewing MCP Status

Use Command Palette: "Claude: Show MCP Servers"

## Development Workflow with Claude Code

### 1. Start a New Story

```
/bmad:bmm:workflows:dev-story 7-2-percentile-display
```

Claude will:
- Load the story context
- Check Atlas for relevant patterns
- Guide implementation step-by-step

### 2. During Development

Use natural language:
- "Run the backend tests"
- "Check the migration status"
- "Show me the current sprint progress"

### 3. Code Review

```
/bmad:bmm:workflows:atlas-code-review 7-2-percentile-display
```

Claude will:
- Adversarially review all changes
- Check architectural compliance
- Validate test coverage
- Feed lessons to Atlas memory

### 4. Deploy

```
/bmad:bmm:workflows:atlas-deploy-story 7-2-percentile-display
```

Claude will:
- Verify story completion
- Commit and push changes
- Update Atlas memory
- Generate deployment summary

## Backend Development

### Setup (One-time)

```bash
cd backend
uv sync
uv pip install git+https://github.com/Brownbull/gabeda_core.git
cp .env.example .env
# Edit .env with your database credentials
```

### Common Commands

```bash
# Run development server
uv run uvicorn app.main:app --reload

# Run tests
uv run pytest

# Run migrations
uv run alembic upgrade head

# Create new migration
uv run alembic revision --autogenerate -m "description"
```

## Frontend Development

### Setup (One-time)

```bash
cd frontend
npm install
cp .env.example .env
# Edit .env with backend URL
```

### Common Commands

```bash
# Run development server
npm run dev

# Run tests
npm run test

# Build for production
npm run build
```

## Environment Variables

### Backend (.env)

```bash
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/db
REDIS_URL=redis://localhost:6379/0
JWT_SECRET=your-secret-key
```

### Frontend (.env)

```bash
VITE_API_URL=http://localhost:8000
```

## Troubleshooting

### Claude Code Not Loading Commands

1. Ensure `.claude/commands/` folder exists
2. Check files have `.md` extension
3. Restart VS Code
4. Check Command Palette for available commands

### MCP Server Connection Issues

1. Check `.mcp.json` configuration
2. Verify required environment variables
3. Use "Claude: Restart MCP Servers" command

### BMAD Workflow Errors

1. Ensure `_bmad/` folder is present
2. Check workflow YAML syntax
3. Verify referenced files exist

## Key Project Facts for Context

- **Project Name**: Ayni (Chilean retail analytics platform)
- **Current Epic**: Epic 7 (Cross-Tenant Benchmarking)
- **Backend**: FastAPI + PostgreSQL + Redis + Celery
- **Frontend**: React 19 + TypeScript + Tailwind
- **Package Manager**: uv (Python), npm (Node)
- **Deployment**: Railway (backend) + Render (frontend)
- **Testing**: pytest (backend), Vitest + Playwright (frontend)
- **Coverage Target**: 70%

## Getting Help

- Check Atlas knowledge fragments for project context
- Use `/bmad:bmm:workflows:workflow-status` to see available workflows
- Consult `docs/sprint-artifacts/` for current stories and epics
- Review `docs/architecture/` for technical decisions

---

**Note**: This setup was created for Claude Code integration. For general project setup, see [README.md](README.md).
