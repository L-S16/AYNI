# CI/CD Secrets Configuration Checklist

**Project**: MasMeCrece
**Platform**: GitHub Actions
**Last Updated**: 2025-11-18

---

## Required Secrets

These secrets MUST be configured for CI/CD to function properly.

### 1. CODECOV_TOKEN ✅ Required

**Purpose**: Upload test coverage reports to Codecov

**How to obtain:**
1. Go to [codecov.io](https://codecov.io)
2. Sign in with GitHub
3. Add your repository
4. Copy the upload token

**How to configure:**
1. Go to GitHub repository → Settings → Secrets and variables → Actions
2. Click "New repository secret"
3. Name: `CODECOV_TOKEN`
4. Value: Paste token from Codecov
5. Click "Add secret"

---

### 2. Database Credentials (If Using Cloud DB)

**Purpose**: Connect to production/staging database for integration tests

**Secrets needed:**
- `DATABASE_URL` - Full connection string
- `DB_PASSWORD` - Database password (if separate)

**Security notes:**
- Use read-only credentials for testing
- Rotate credentials quarterly
- Never commit credentials to code

---

## Optional Secrets

These enhance CI/CD functionality but are not required.

### 3. K6_CLOUD_TOKEN ⚠️ Optional

**Purpose**: Upload performance test results to k6 Cloud for analysis

**How to obtain:**
1. Sign up at [k6.io/cloud](https://k6.io/cloud)
2. Go to Account Settings → API Token
3. Generate new token

**How to configure:**
1. Add as repository secret
2. Name: `K6_CLOUD_TOKEN`
3. Value: Token from k6 Cloud

**Benefits:**
- Historical performance trends
- Detailed analysis reports
- Performance regression detection

---

### 4. SLACK_WEBHOOK ⚠️ Optional

**Purpose**: Send test failure notifications to Slack

**How to obtain:**
1. Go to Slack → Apps → Incoming Webhooks
2. Add to workspace
3. Choose channel
4. Copy webhook URL

**How to configure:**
1. Add as repository secret
2. Name: `SLACK_WEBHOOK`
3. Value: Webhook URL

**Notification format:**
```
❌ Test failures in PR #123
- Backend: Failed
- E2E: Passed
- Performance: Failed
View details: [link]
```

---

### 5. RAILWAY_TOKEN ⚠️ Optional

**Purpose**: Deploy to Railway from CI

**How to obtain:**
1. Go to Railway dashboard → Account Settings
2. Generate API token

**How to configure:**
1. Add as repository secret
2. Name: `RAILWAY_TOKEN`
3. Value: API token

---

### 6. SENTRY_DSN ⚠️ Optional

**Purpose**: Error tracking in test environments

**How to obtain:**
1. Create project in Sentry
2. Go to Settings → Client Keys
3. Copy DSN

**How to configure:**
1. Add as repository secret
2. Name: `SENTRY_DSN`
3. Value: DSN URL

---

## Environment Variables (Not Secret)

These can be set directly in workflow files:

```yaml
env:
  NODE_ENV: test
  ENVIRONMENT: ci
  CI: true
  DATABASE_URL: postgresql://user:pass@localhost:5432/test_db
  REDIS_URL: redis://localhost:6379
  JWT_SECRET_KEY: test-secret-key-for-ci-only
```

---

## Security Best Practices

### 1. Secret Rotation

| Secret | Rotation Frequency | Last Rotated |
|--------|-------------------|--------------|
| Database passwords | Quarterly | - |
| API tokens | Annually | - |
| Webhook URLs | When compromised | - |

### 2. Access Control

- Limit secret access to specific workflows
- Use environment-specific secrets
- Review access logs monthly

### 3. Secret Naming Convention

```
<SERVICE>_<ENVIRONMENT>_<TYPE>

Examples:
- DB_PROD_PASSWORD
- SLACK_CI_WEBHOOK
- K6_CLOUD_TOKEN
```

### 4. Never Store Secrets In:

- ❌ Source code
- ❌ .env files in repository
- ❌ Docker images
- ❌ CI configuration files
- ❌ Documentation

### 5. Use GitHub Environments

For production secrets:

```yaml
environment:
  name: production
  url: https://masmecrece.com

# Requires approval for production deployments
```

---

## Verification Checklist

After configuring secrets, verify:

- [ ] Codecov integration working (check PR for coverage comments)
- [ ] k6 Cloud receiving results (if configured)
- [ ] Slack notifications arriving (if configured)
- [ ] All CI workflows passing
- [ ] No secrets exposed in logs

---

## Troubleshooting

### Secret Not Available in Workflow

**Check:**
1. Secret name matches exactly (case-sensitive)
2. Secret is in correct repository
3. Workflow has permission to access secrets

**Debug:**
```yaml
- name: Debug secrets
  run: |
    echo "Has Codecov: ${{ secrets.CODECOV_TOKEN != '' }}"
    echo "Has K6: ${{ secrets.K6_CLOUD_TOKEN != '' }}"
```

### Codecov Not Reporting

**Check:**
1. Token is valid
2. Coverage files are generated
3. Upload step is not skipped

**Fix:**
```yaml
- name: Upload coverage
  uses: codecov/codecov-action@v3
  with:
    token: ${{ secrets.CODECOV_TOKEN }}
    fail_ci_if_error: false  # Don't fail if upload fails
```

---

## Repository Settings

### Required Permissions

Go to Settings → Actions → General:

- ✅ Actions permissions: Allow all actions
- ✅ Workflow permissions: Read and write
- ✅ Allow GitHub Actions to create PRs

### Branch Protection Rules

For `main` branch:

- ✅ Require status checks:
  - backend-tests
  - frontend-tests
  - e2e-tests
  - rls-security
- ✅ Require branches to be up to date
- ✅ Require conversation resolution
- ⚠️ Consider: Require code review

---

## Quick Setup Script

```bash
#!/bin/bash
# Quick setup for CI secrets

echo "Setting up CI/CD secrets for MasMeCrece"
echo "========================================="
echo ""
echo "1. CODECOV_TOKEN (Required)"
echo "   Go to: https://codecov.io"
echo "   Get token for: github.com/Brownbull/ayni"
echo ""
echo "2. K6_CLOUD_TOKEN (Optional)"
echo "   Go to: https://k6.io/cloud"
echo "   Generate API token"
echo ""
echo "3. SLACK_WEBHOOK (Optional)"
echo "   Go to: Your Slack workspace → Apps → Incoming Webhooks"
echo ""
echo "Add secrets at:"
echo "https://github.com/Brownbull/ayni/settings/secrets/actions"
```

---

## Contact

For CI/CD issues or secret management questions:
- GitHub Issues: [github.com/Brownbull/ayni/issues](https://github.com/Brownbull/ayni/issues)
- Documentation: [docs/ci.md](./ci.md)

---

*Generated by Test Architect (tea) - CI/CD Secrets Checklist*
*Security First - Never Commit Secrets*
