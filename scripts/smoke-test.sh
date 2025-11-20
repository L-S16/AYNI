#!/bin/bash
# Smoke Test Suite for MasMeCrece
# Purpose: Run critical path tests with production-like configuration
# Target: < 2 minutes execution time
set -e

echo "🧪 Running smoke tests with production-like configuration..."
echo ""

# Set production-like environment variables
export RATE_LIMIT_ENABLED=true
export EMAIL_PROVIDER=console
export DATABASE_URL="${DATABASE_URL:-postgresql://postgres:postgres@localhost:5432/test_db}"
export REDIS_URL="${REDIS_URL:-redis://localhost:6379/0}"

# Track start time
START_TIME=$(date +%s)

# Run smoke tests
echo "📍 Backend directory: $(pwd)/backend"
cd backend

echo ""
echo "Running smoke tests..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

uv run pytest tests/ \
  -m smoke \
  -v \
  --maxfail=5 \
  --tb=short \
  --co -q 2>/dev/null | head -20

echo ""
echo "Executing smoke tests..."
uv run pytest tests/ \
  -m smoke \
  -v \
  --maxfail=5 \
  --tb=short

# Calculate execution time
END_TIME=$(date +%s)
DURATION=$((END_TIME - START_TIME))

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ Smoke tests passed!"
echo "⏱️  Execution time: ${DURATION}s (target: < 120s)"

if [ $DURATION -ge 120 ]; then
  echo "⚠️  Warning: Execution time exceeds 2-minute target"
  exit 1
fi
