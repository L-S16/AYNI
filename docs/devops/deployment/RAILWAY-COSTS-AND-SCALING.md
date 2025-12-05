# Railway Costs and Scaling Guide

Guide for managing Railway costs during development and scaling for production traffic.

## Current Architecture

| Service | Purpose | Always Running? |
|---------|---------|-----------------|
| **Postgres** | Database | Yes |
| **Redis** | Celery message broker | Yes |
| **ayni-backend** | FastAPI REST API | Depends on traffic |
| **ayni-celery-worker** | Background task processing | Yes |
| **ayni-flower** | Celery monitoring dashboard | No (only for debugging) |

## Railway Pricing Overview

| Resource | Cost |
|----------|------|
| CPU | $20/vCPU/month |
| RAM | $10/GB/month |
| Network Egress | $0.05/GB |
| Volume Storage | $0.15/GB/month |

**Pro plan includes:** $20/month of resource usage

---

## Development/Pre-Production Settings (Minimize Costs)

**Target: ~$10-15/month**

### Recommended Resource Limits

| Service | CPU | Memory | Serverless | Replicas |
|---------|-----|--------|------------|----------|
| **Postgres** | 0.5 vCPU | 256 MB | OFF | 1 |
| **Redis** | 0.5 vCPU | 256 MB | OFF | 1 |
| **ayni-backend** | 1 vCPU | 512 MB | ON | 1 |
| **ayni-celery-worker** | 1 vCPU | **1 GB** | OFF | 1 |
| **ayni-flower** | 0.5 vCPU | 256 MB | ON | 1 |

> **Note:** Celery worker needs 1 GB minimum because gabeda_core enrichment
> loads transactions into pandas DataFrames, which requires ~2-3x data size in memory.

### How to Configure

1. Go to Railway Dashboard → Select service → **Settings**
2. Scroll to **Resource Limits**
3. Set CPU and Memory limits
4. Enable **Serverless** for services that can sleep

### Cost-Saving Features

#### 1. Enable Serverless (App Sleeping)
Services automatically sleep after 10 minutes of no traffic.

**Enable for:**
- ✅ `ayni-flower` (monitoring, rarely used)
- ✅ `ayni-backend` (if not in active development)

**Keep OFF for:**
- ❌ `Postgres` (database must be available)
- ❌ `Redis` (broker must be available for Celery)
- ❌ `ayni-celery-worker` (needs to process tasks)

#### 2. Delete Non-Essential Services
During development, you may not need Flower at all:
- Delete `ayni-flower` service
- Redeploy only when debugging Celery tasks

#### 3. Use Smaller Database Plan
Railway Postgres defaults may be oversized. Use the smallest plan.

---

## Production Settings (Scale for Traffic)

**Target: Handle real user traffic with reliability**

### Small Production (~100 users, ~1000 transactions/day)

| Service | CPU | Memory | Serverless | Replicas |
|---------|-----|--------|------------|----------|
| **Postgres** | 1 vCPU | 1 GB | OFF | 1 |
| **Redis** | 0.5 vCPU | 512 MB | OFF | 1 |
| **ayni-backend** | 2 vCPU | 1 GB | OFF | 1 |
| **ayni-celery-worker** | 2 vCPU | 1 GB | OFF | 1 |
| **ayni-flower** | 0.5 vCPU | 256 MB | ON | 1 |

**Estimated cost:** ~$30-40/month

### Medium Production (~500 users, ~10,000 transactions/day)

| Service | CPU | Memory | Serverless | Replicas |
|---------|-----|--------|------------|----------|
| **Postgres** | 2 vCPU | 2 GB | OFF | 1 |
| **Redis** | 1 vCPU | 1 GB | OFF | 1 |
| **ayni-backend** | 2 vCPU | 2 GB | OFF | 2 |
| **ayni-celery-worker** | 2 vCPU | 2 GB | OFF | 2 |
| **ayni-flower** | 0.5 vCPU | 512 MB | ON | 1 |

**Estimated cost:** ~$80-100/month

### Large Production (~2000+ users)

| Service | CPU | Memory | Serverless | Replicas |
|---------|-----|--------|------------|----------|
| **Postgres** | 4 vCPU | 4 GB | OFF | 1 |
| **Redis** | 2 vCPU | 2 GB | OFF | 1 |
| **ayni-backend** | 4 vCPU | 4 GB | OFF | 3+ |
| **ayni-celery-worker** | 4 vCPU | 4 GB | OFF | 3+ |
| **ayni-flower** | 1 vCPU | 512 MB | ON | 1 |

**Estimated cost:** ~$200-300/month

---

## When to Scale Up

### Signs You Need More Resources

| Symptom | Likely Cause | Solution |
|---------|--------------|----------|
| API responses slow (>2s) | Backend CPU/Memory | Increase backend resources or add replica |
| Background tasks delayed | Celery worker overloaded | Increase worker resources or add replica |
| Database connection errors | Postgres maxed out | Increase Postgres memory |
| OOM (Out of Memory) crashes | Memory limit too low | Increase memory limit |
| High latency during uploads | Worker processing slow | Increase worker CPU/Memory |

### Scaling Steps

1. **Check Railway Metrics**
   - Go to service → **Metrics** tab
   - Look for CPU/Memory usage near 100%

2. **Identify Bottleneck**
   - Backend slow? → Scale `ayni-backend`
   - Tasks queued? → Scale `ayni-celery-worker`
   - DB slow? → Scale `Postgres`

3. **Scale Vertically First** (increase resources)
   - Cheaper and simpler
   - Double CPU/Memory of bottleneck service

4. **Scale Horizontally** (add replicas)
   - When vertical scaling isn't enough
   - Add replicas for `ayni-backend` and `ayni-celery-worker`
   - Note: Postgres and Redis typically don't need replicas at this scale

---

## Monitoring Costs

### Railway Dashboard
1. Go to **Workspace** → **Usage**
2. See breakdown by service
3. Set **Usage Limits** to prevent surprise bills

### Set Usage Limits
1. Workspace → Settings → Usage
2. Set a monthly limit (e.g., $30)
3. Railway will notify you before hitting the limit

---

## Service-Specific Notes

### Postgres
- Memory is the main cost driver
- Connection pooling helps reduce memory needs
- Consider Railway's managed Postgres tiers for production

### Redis
- Very lightweight for our use case
- 256-512 MB is plenty for Celery broker
- Can stay at minimum resources

### ayni-backend (FastAPI)
- CPU-bound during request processing
- Memory-efficient (Python async)
- Benefits from serverless during low traffic
- Scale horizontally for high traffic

### ayni-celery-worker
- CPU-bound during enrichment tasks
- Memory needed for gabeda_core processing
- Cannot use serverless (must stay running)
- Scale horizontally for more concurrent tasks

### ayni-flower
- Very lightweight monitoring UI
- Should almost always use serverless
- Consider deleting if not actively debugging

---

## Cost Optimization Checklist

### Development Phase
- [ ] Enable serverless on `ayni-flower`
- [ ] Enable serverless on `ayni-backend` (if not actively testing)
- [ ] Set all services to minimum resources (0.5-1 vCPU, 256-512 MB)
- [ ] Consider removing `ayni-flower` entirely
- [ ] Set usage limit at $20-25

### Pre-Production Testing
- [ ] Disable serverless on `ayni-backend`
- [ ] Increase backend/worker to 1 vCPU, 512 MB
- [ ] Keep `ayni-flower` serverless or removed
- [ ] Set usage limit at $30-40

### Production Launch
- [ ] Disable serverless on all main services
- [ ] Scale based on expected traffic (see tables above)
- [ ] Enable monitoring and alerts
- [ ] Set usage limit with buffer (150% of expected)
- [ ] Consider dedicated Postgres plan

---

## Quick Reference: Railway CLI Commands

```bash
# Check current services
railway status

# View logs
railway logs --service ayni-backend

# View all services
railway service list

# Connect to database
railway run psql
```

---

## Related Documentation

- [Railway Pricing](https://docs.railway.com/reference/pricing)
- [Railway Serverless](https://docs.railway.com/reference/app-sleeping)
- [Optimize Usage Guide](https://docs.railway.com/guides/optimize-usage)
- [Deployment Checklist](./DEPLOYMENT-SUCCESS-CHECKLIST.md)
