# Flower Railway Deployment Troubleshooting

**Status**: IN PROGRESS
**Last Updated**: 2025-12-05
**Story**: 4-11 Epic 4 Deployment and Verification (Follow-up)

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

## Next Steps

1. [ ] Fix port configuration in Railway UI (5555 → 8080 or vice versa)
2. [ ] Remove or fix healthcheck path
3. [ ] Verify Config File path is being used
4. [ ] Redeploy and test
5. [ ] If still failing, try Option B (direct settings without config file)
