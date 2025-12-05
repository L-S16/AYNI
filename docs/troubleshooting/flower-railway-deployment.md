# Flower Railway Deployment Troubleshooting

**Status**: ✅ RESOLVED
**Last Updated**: 2025-12-05
**Story**: 4-11 Epic 4 Deployment and Verification (Follow-up)
**Resolution Date**: 2025-12-05

## Current Issue

Flower monitoring dashboard at https://ayni-flower-production.up.railway.app/ returns **502 Bad Gateway** despite:
- Deployment showing SUCCESS
- Logs showing Flower starting and connecting to Redis

## Railway Service Configuration (from Screenshots 2025-12-05)

### Source Settings
- **Source Repo**: Brownbull/ayni
- **Root Directory**: `/backend`
- **Branch**: main (auto-deploy enabled)

### Networking Settings
- **Public Domain**: ayni-flower-production.up.railway.app
- **Port**: 5555 · Metal Edge ⚠️ **ISSUE: Should be $PORT (8080)**
- **Private Domain**: ayni-flower.railway.internal

### Build Settings
- **Builder**: Nixpacks (Deprecated)
- **Metal Build Environment**: ENABLED
- **Custom Build Command**: `pip install uv && uv sync`

### Deploy Settings
- **Custom Start Command**: Shows uvicorn command ⚠️ **ISSUE: Reading from wrong file**
- **Healthcheck Path**: `/health` ⚠️ **ISSUE: Flower doesn't have /health endpoint**
- **Healthcheck Timeout**: 100 seconds
- **Restart Policy**: On Failure (10 retries)

### Config-as-code
- **Railway Config File**: `/backend/railway.flower.json`

## Root Cause Analysis

### Issue 1: Port Mismatch
The Public Networking shows **Port 5555** but:
- Railway's `$PORT` environment variable is `8080`
- Our config uses `--port=${PORT:-8080}`
- Flower logs show: "Visit me at http://0.0.0.0:8080"

**Fix**: Change the Port in Networking settings from 5555 to 8080, or configure Railway to use the PORT env var.

### Issue 2: Healthcheck Path
Flower doesn't expose a `/health` endpoint. Railway may be failing healthchecks.

**Fix**: Either:
1. Remove the healthcheck path (leave it empty)
2. Use `/` as the healthcheck path (Flower serves the dashboard there)
3. Use `/healthcheck` (some Flower versions support this)

### Issue 3: Start Command Override
The Deploy section shows it's reading from `/backend/railway.json` (the main backend config) not the Flower config.

**Evidence**: Start command shows `uv sync && PYTHONPATH=/app:$PYTHONPATH uv run alembic upgrade head && uv run uvicorn app.main:app --host 0.0.0.0 --port $PORT`

This means:
1. The Config File path setting isn't being respected
2. Railway may be auto-detecting railway.json in the root directory

## Config Files Available

### `/backend/railway.flower.json` (Current)
```json
{
  "$schema": "https://railway.app/railway.schema.json",
  "deploy": {
    "startCommand": "uv sync && echo 'PORT='$PORT && uv run celery -b $REDIS_URL flower --address=0.0.0.0 --port=${PORT:-8080} --basic_auth=$FLOWER_BASIC_AUTH --persistent=True --xheaders=True --url_prefix=",
    "restartPolicyType": "ON_FAILURE",
    "restartPolicyMaxRetries": 10
  }
}
```

### `/backend/nixpacks.flower.toml` (Alternative)
```toml
[phases.setup]
nixPkgs = ["python312"]

[phases.install]
cmds = ["pip install uv && uv sync"]

[start]
cmd = "uv run celery -b $REDIS_URL flower --address=0.0.0.0 --port=$PORT --basic_auth=$FLOWER_BASIC_AUTH --persistent=True"
```

## Recommended Fixes

### Option A: Fix Railway UI Settings
1. **Networking → Port**: Change from 5555 to **8080** (or delete and let Railway auto-detect)
2. **Deploy → Healthcheck Path**: Clear it (empty) or set to `/`
3. **Deploy → Custom Start Command**: Clear it and let it read from config file
4. Trigger manual redeploy

### Option B: Use Direct Settings (No Config File)
1. Clear the Config File path
2. Set Custom Start Command directly to:
   ```
   uv sync && uv run celery -b $REDIS_URL flower --address=0.0.0.0 --port=$PORT --basic_auth=$FLOWER_BASIC_AUTH --persistent=True
   ```
3. Clear Healthcheck Path
4. Trigger redeploy

### Option C: Match Port to Existing Configuration
1. If Railway is forcing port 5555:
   - Update `railway.flower.json` to use `--port=5555` instead of `--port=${PORT:-8080}`
   - Or set `PORT=5555` in Variables

## Git Commits Related to Flower (2025-12-05)

```
f792fa8 feat: add nixpacks.flower.toml for Flower deployment
14efc29 fix: add xheaders and url_prefix for Railway reverse proxy
d97134f fix: add --persistent flag and use celery directly for Flower
c84e539 debug: log PORT variable to diagnose Flower connectivity
a7ffb77 fix: use -b flag for Celery broker in Flower command
2f6fae9 fix: use 'celery flower' subcommand instead of standalone flower
880ac97 fix: run Flower standalone without loading Celery app
e89dcec debug: add logging to Flower startup
abceb86 fix: bind Flower to 0.0.0.0 for Railway access
ba61147 fix: correct broker argument position for Celery flower
441a28c fix: pass broker URL explicitly to Flower
f8893ac fix: use 'uv run' for Flower to ensure correct virtual environment
ebd9adf feat: add railway.flower.json config for Flower service
```

## Previous Working Configuration (Git History)

From commit `f1fdafa` (Nov 13, 2025) - this was the original nixpacks approach that worked:
```toml
[phases.setup]
nixPkgs = ["python312", "pip"]

[phases.install]
cmds = ["cd backend && pip install -r requirements.txt"]

[start]
cmd = "cd backend && celery -A app.workers.celery_app flower --port=5555 --basic-auth=$FLOWER_BASIC_AUTH"
```

Note: This used **port 5555** and loaded the full Celery app with `-A`.

## Environment Variables Required

- `REDIS_URL`: Redis connection string (set via Railway Redis service)
- `FLOWER_BASIC_AUTH`: Format `username:password` (e.g., `admin:928236543`)
- `PORT`: Automatically set by Railway (usually 8080)

## Testing Commands

```bash
# Test if Flower is accessible
curl -s -w "\nHTTP Status: %{http_code}" https://ayni-flower-production.up.railway.app/

# Test with basic auth
curl -s -u "admin:928236543" https://ayni-flower-production.up.railway.app/

# Check Railway deployment logs
railway logs --service ayni-flower
```

## Resolution (2025-12-05)

### What Fixed It

1. **Hardcoded port 5555** in `railway.flower.json` to match Railway Networking configuration
2. **Disabled healthcheck** by setting `healthcheckPath: null` (Flower has no `/health` endpoint)
3. **Ensured Config File path** in Railway UI pointed to `/backend/railway.flower.json`

### Final Working Configuration

**File**: `/backend/railway.flower.json`
```json
{
  "$schema": "https://railway.app/railway.schema.json",
  "deploy": {
    "startCommand": "uv sync && uv run celery -b $REDIS_URL flower --address=0.0.0.0 --port=5555 --basic_auth=$FLOWER_BASIC_AUTH --persistent=True",
    "healthcheckPath": null,
    "healthcheckTimeout": null,
    "restartPolicyType": "ON_FAILURE",
    "restartPolicyMaxRetries": 10
  }
}
```

### Railway UI Settings Required

| Setting | Value |
|---------|-------|
| Root Directory | `/backend` |
| Config File (Config-as-code) | `/backend/railway.flower.json` |
| Public Networking Port | 5555 |
| Healthcheck Path | (empty/null - set via config file) |

### Verification

```bash
# Without auth - returns 401 (expected)
curl -s https://ayni-flower-production.up.railway.app/
# Output: Access denied

# With auth - returns Flower dashboard HTML
curl -s -u "admin:928236543" https://ayni-flower-production.up.railway.app/
# Output: <!doctype html><html>... Flower dashboard ...
```

**Dashboard URL**: https://ayni-flower-production.up.railway.app/
**Credentials**: Set via `FLOWER_BASIC_AUTH` environment variable

## Lessons Learned (For Retrospective)

### Key Takeaways

1. **Railway port configuration is NOT automatic for all services**
   - The `$PORT` env var is set by Railway (usually 8080)
   - BUT the Networking → Port setting can be different (e.g., 5555)
   - If these don't match, you get 502 errors
   - **Standard**: Always verify Networking port matches the port your app listens on

2. **Config file path must be explicitly set per service**
   - Railway auto-detects `railway.json` in root directory
   - For multi-service repos, each service needs its own config file
   - Set the path in Config-as-code → Railway Config File
   - **Standard**: Use naming convention `railway.<service>.json`

3. **Healthchecks can block deployments silently**
   - If your app doesn't have the expected healthcheck endpoint, Railway marks it unhealthy
   - Set `healthcheckPath: null` in config to disable
   - Or implement a `/health` endpoint in your app
   - **Standard**: Always verify healthcheck compatibility before deploying

4. **Flower-specific requirements**
   - Use `celery flower` subcommand (not standalone `flower` binary)
   - Use `-b $REDIS_URL` for broker (not `--broker`)
   - Use `--address=0.0.0.0` to bind to all interfaces
   - Use `--persistent=True` to keep task history
   - Basic auth format: `--basic_auth=user:password`

### Debugging Strategy That Worked

1. Check deployment status (SUCCESS doesn't mean app is healthy)
2. Check deployment logs for startup messages
3. Compare Networking port vs app listening port
4. Check if healthcheck is failing
5. Verify config file is being read (check `configFile` in deployment meta)

## Commits Related to This Fix

| Commit | Description |
|--------|-------------|
| `e997b77` | **FINAL FIX**: port 5555, disable healthcheck |
| `f792fa8` | Added nixpacks.flower.toml alternative |
| `14efc29` | Added xheaders for reverse proxy |
| `d97134f` | Added --persistent flag |
| `c84e539` | Debug PORT variable logging |
| `a7ffb77` | Use -b flag for broker |
| `2f6fae9` | Use celery flower subcommand |
| `880ac97` | Attempt standalone flower (failed) |
| `ebd9adf` | Initial railway.flower.json |

Total debugging time: ~2 hours across multiple iterations
