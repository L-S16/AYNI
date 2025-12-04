# Frontend Authentication Debugging Guide

**Story 3.2 - Manual Testing Support**

## Issue: 403 "Could not validate credentials" on Demo Status Endpoint

### Root Cause Analysis

The `/demo/demo-status` endpoint requires JWT authentication (see [backend/app/api/deps.py:116-163](../../backend/app/api/deps.py#L116-L163)). The 403 error indicates that the JWT token is either:

1. **Missing** - Not stored in localStorage after login
2. **Not being sent** - Axios interceptor not attaching Authorization header
3. **Invalid** - Token is malformed, expired, or has wrong signature
4. **Wrong format** - Header format should be `Authorization: Bearer <token>`

### Backend Authentication Flow

```python
# deps.py:116-163
async def get_current_user(session: SessionDep, token: TokenDep) -> User:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[security.ALGORITHM])
        # ... validate user ...
    except (InvalidTokenError, ValidationError):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Could not validate credentials",  # ← This error
        )
```

### Frontend Authentication Flow

1. **Login** ([useAuth.ts:30-59](../../frontend/src/hooks/useAuth.ts#L30-L59))
   - POST `/login/access-token`
   - Store `access_token` in localStorage
   - Store `refresh_token` in localStorage

2. **Request Interceptor** ([client.ts:50-64](../../frontend/src/api/client.ts#L50-L64))
   - Get token from localStorage
   - Attach `Authorization: Bearer ${token}` header

3. **Response Interceptor** ([client.ts:67-157](../../frontend/src/api/client.ts#L67-L157))
   - Handle 401 responses with token refresh
   - Retry failed requests with new token

---

## Diagnostic Steps

### 1. Check if Backend is Running

```bash
# Test health endpoint
curl http://localhost:8000/health
# Expected: {"status":"healthy"}

# Test API health endpoint
curl http://localhost:8000/api/v1/health
# Expected: Detailed health check response
```

### 2. Run Backend Authentication Test

```bash
cd /home/khujta/projects/bmad/masmecrece
./test-demo-status.sh
```

This script will:
- Login with test credentials
- Extract JWT token
- Call demo-status endpoint with token
- Show diagnostic information

**Expected Output:**
```
✅ SUCCESS: Demo status endpoint is working correctly!
```

**If you see errors**, the script will guide you on what to check.

---

### 3. Check Browser localStorage

Open browser DevTools (F12) and run in Console:

```javascript
// Check if tokens exist in localStorage
console.log('Access Token:', localStorage.getItem('access_token'))
console.log('Refresh Token:', localStorage.getItem('refresh_token'))

// If null, you need to login again
// If exists, verify it looks like a JWT (3 parts separated by dots)
const token = localStorage.getItem('access_token')
if (token) {
  const parts = token.split('.')
  console.log(`Token has ${parts.length} parts (should be 3)`)

  // Decode payload (middle part) to inspect claims
  try {
    const payload = JSON.parse(atob(parts[1]))
    console.log('Token Payload:', payload)
    console.log('Expires:', new Date(payload.exp * 1000))
    console.log('Is Expired?', Date.now() > payload.exp * 1000)
  } catch (e) {
    console.error('Invalid token format:', e)
  }
}
```

---

### 4. Check Network Requests

Open DevTools → Network tab, then trigger the demo-status request:

1. **Check Request Headers:**
   ```
   Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
   ```

   ❌ **If missing**, the Axios interceptor is not working:
   - Check if `access_token` exists in localStorage
   - Check if apiClient is being used (not plain axios)
   - Check browser console for interceptor errors

2. **Check Response:**
   - **200 OK** → Authentication working correctly
   - **403 Forbidden** → Token is invalid or expired
   - **500 Internal Server Error** → Backend bug (check backend logs)
   - **CORS error** → CORS configuration issue

---

### 5. Test API Call Manually from Browser Console

```javascript
// Test demo-status endpoint from browser console
const token = localStorage.getItem('access_token')

fetch('http://localhost:8000/api/v1/demo/demo-status', {
  headers: {
    'Authorization': `Bearer ${token}`,
    'Content-Type': 'application/json'
  }
})
  .then(res => res.json())
  .then(data => console.log('Response:', data))
  .catch(err => console.error('Error:', err))
```

**Expected Response:**
```json
{
  "status": "success",
  "data": {
    "demo_created": false,
    "has_companies": false
  }
}
```

---

## Common Issues & Fixes

### Issue 1: Token Missing from localStorage

**Symptoms:**
- `localStorage.getItem('access_token')` returns `null`
- No Authorization header in Network requests

**Fix:**
1. Login again via the UI
2. Check browser console for login errors
3. Verify login response includes `access_token` field

---

### Issue 2: Token Expired

**Symptoms:**
- Token exists but API returns 403
- Token decode shows `exp` timestamp in the past

**Fix:**
1. Logout and login again to get fresh token
2. Or wait for automatic refresh (should happen on 401 responses)

---

### Issue 3: CORS Configuration

**Symptoms:**
- Browser console shows CORS errors
- Network tab shows request blocked

**Fix:**
1. Check backend `.env` has correct CORS origins:
   ```bash
   BACKEND_CORS_ORIGINS=["http://localhost:5173"]
   ```
2. Restart backend after changing `.env`
3. Clear browser cache and reload

---

### Issue 4: Multiple Frontend Instances

**Symptoms:**
- Sometimes works, sometimes doesn't
- Port conflicts

**Fix:**
1. Kill all Vite processes:
   ```bash
   pkill -f vite
   ```
2. Start frontend once:
   ```bash
   cd frontend && npm run dev
   ```

---

### Issue 5: Backend Not Running

**Symptoms:**
- Network requests fail immediately
- `ERR_CONNECTION_REFUSED` in browser console

**Fix:**
1. Start backend:
   ```bash
   cd backend
   export DATABASE_URL="postgresql://postgres:postgres@localhost:5432/app"
   uv run uvicorn app.main:app --reload
   ```
2. Verify backend running:
   ```bash
   curl http://localhost:8000/health
   ```

---

## Quick Reset Procedure

If nothing works, try a full reset:

```bash
# 1. Stop all processes
pkill -f uvicorn
pkill -f vite

# 2. Clear browser data
# DevTools → Application → Clear storage → Clear site data

# 3. Start backend
cd /home/khujta/projects/bmad/masmecrece/backend
export DATABASE_URL="postgresql://postgres:postgres@localhost:5432/app"
export RATE_LIMIT_ENABLED=false
uv run uvicorn app.main:app --reload

# 4. Start frontend (in new terminal)
cd /home/khujta/projects/bmad/masmecrece/frontend
npm run dev

# 5. Test in browser
# Navigate to: http://localhost:5173
# Login with test credentials
# Check console for errors
```

---

## Contact Points for Issues

- **Authentication logic**: [backend/app/api/deps.py](../../backend/app/api/deps.py)
- **Login hook**: [frontend/src/hooks/useAuth.ts](../../frontend/src/hooks/useAuth.ts)
- **API client**: [frontend/src/api/client.ts](../../frontend/src/api/client.ts)
- **Demo endpoints**: [backend/app/api/routes/demo.py](../../backend/app/api/routes/demo.py)
