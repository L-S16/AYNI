# Authentication Debugging Guide - Story 3.2

## Current Issue: 403 "Could not validate credentials"

When you logged in and the Dashboard tried to load, it made a request to `/api/v1/demo/demo-status` which failed with a **403 Forbidden** error.

### Root Cause

The `/demo/demo-status` endpoint requires JWT authentication. The 403 error means one of these is happening:

1. **JWT token is missing from the request** (not stored in localStorage after login)
2. **JWT token is not being sent** (Axios interceptor issue)
3. **JWT token is invalid/expired** (token validation failed on backend)

---

## Quick Diagnostic Steps

### Step 1: Check if You're Actually Logged In

Open browser DevTools (F12) → Console tab and paste:

```javascript
// Check authentication state
const token = localStorage.getItem('access_token')
console.log('Access Token:', token ? 'EXISTS ✓' : 'MISSING ✗')
console.log('Token length:', token?.length || 0)

// Decode and inspect token (if exists)
if (token) {
  const parts = token.split('.')
  if (parts.length === 3) {
    try {
      const payload = JSON.parse(atob(parts[1]))
      console.log('Token User ID:', payload.sub)
      console.log('Token Expires:', new Date(payload.exp * 1000))
      console.log('Is Expired?', Date.now() > payload.exp * 1000 ? '✗ YES' : '✓ NO')
    } catch (e) {
      console.error('❌ Invalid token format')
    }
  } else {
    console.error('❌ Token does not have 3 parts (invalid JWT format)')
  }
} else {
  console.error('❌ No access token found - you need to login again')
}
```

**Expected Output if working:**
```
Access Token: EXISTS ✓
Token length: 187
Token User ID: 1
Token Expires: Wed Nov 20 2025 23:00:00 GMT-0300
Is Expired? ✓ NO
```

**If token is missing or expired**, you need to:
1. Logout (if possible)
2. Clear localStorage: `localStorage.clear()`
3. Login again

---

### Step 2: Test API Call Manually

Still in the browser Console, test the endpoint directly:

```javascript
// Manual test of demo-status endpoint
const token = localStorage.getItem('access_token')

if (!token) {
  console.error('❌ No token found. Login first.')
} else {
  fetch('http://localhost:8000/api/v1/demo/demo-status', {
    method: 'GET',
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json'
    }
  })
    .then(async response => {
      console.log('Status:', response.status)
      const data = await response.json()
      console.log('Response:', data)

      if (response.status === 200) {
        console.log('✅ SUCCESS: Authentication working correctly!')
      } else if (response.status === 403) {
        console.error('❌ 403: Token is invalid or expired')
      } else {
        console.error('❌ Unexpected error')
      }
    })
    .catch(err => {
      console.error('❌ Network error:', err)
    })
}
```

**Expected Output if working:**
```
Status: 200
Response: {status: "success", data: {demo_created: false, has_companies: false}}
✅ SUCCESS: Authentication working correctly!
```

---

### Step 3: Check Network Requests

1. Open DevTools → **Network** tab
2. Reload the page (or navigate to Dashboard)
3. Find the `demo-status` request
4. Click on it and check **Request Headers** section

**What to look for:**

✅ **GOOD** - Request has Authorization header:
```
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

❌ **BAD** - No Authorization header (Axios interceptor not working)

---

## Common Issues & Solutions

### Issue 1: Token Not Stored After Login

**Symptom:** `localStorage.getItem('access_token')` returns `null`

**Solution:**
1. Check browser Console for errors during login
2. Check Network tab → `/login/access-token` response includes `access_token` field
3. Clear browser cache and cookies, try again
4. If using Chrome, check if site permissions block localStorage

---

### Issue 2: Token Expired

**Symptom:** Token exists but decode shows expired timestamp

**Solution:**
```javascript
// Clear expired token and login again
localStorage.clear()
// Then navigate to /login and login again
```

---

### Issue 3: Axios Interceptor Not Attaching Header

**Symptom:** Token exists in localStorage but Network request has no Authorization header

**Solution:**
1. Check if `apiClient` from `api/client.ts` is being used (not plain `axios`)
2. Check [Demo API client](frontend/src/api/demo.ts) imports from `./client` not `axios`
3. Check browser console for interceptor errors

---

### Issue 4: CORS Issues

**Symptom:** CORS errors in console, requests blocked

**Solution:**
1. Verify backend is running on `http://localhost:8000`
2. Verify frontend is running on `http://localhost:5173`
3. Check backend `.env` file:
   ```bash
   BACKEND_CORS_ORIGINS=["http://localhost:5173"]
   ```
4. Restart backend after changing `.env`

---

## Backend Diagnostic Test

I've created a test script that validates the backend endpoint works with proper authentication.

**Note:** You'll need to update the credentials in the script to match a valid user in your database.

```bash
# Run the diagnostic test
cd /home/khujta/projects/bmad/masmecrece
./test-demo-status.sh
```

This will:
1. Login with test credentials
2. Extract JWT token
3. Call `/demo/demo-status` with the token
4. Show if it works or what's wrong

---

## Full Reset Procedure

If nothing else works, try a complete reset:

### 1. Kill all running processes
```bash
# Kill backend
pkill -f uvicorn

# Kill frontend
pkill -f vite
```

### 2. Clear browser data
- Open DevTools → Application tab
- Left sidebar → Storage → Clear storage
- Click "Clear site data" button

### 3. Start backend
```bash
cd /home/khujta/projects/bmad/masmecrece/backend
export DATABASE_URL="postgresql://postgres:postgres@localhost:5432/app"
export RATE_LIMIT_ENABLED=false
export EMAIL_PROVIDER=console
uv run uvicorn app.main:app --reload
```

Wait for: `Application startup complete`

### 4. Start frontend (new terminal)
```bash
cd /home/khujta/projects/bmad/masmecrece/frontend
npm run dev
```

Wait for: `Local: http://localhost:5173/`

### 5. Test in browser
1. Open `http://localhost:5173`
2. Login with your credentials
3. Check DevTools Console for errors
4. Run the diagnostic scripts from Step 1 & 2 above

---

## Understanding the Authentication Flow

### Backend ([backend/app/api/deps.py:116-163](backend/app/api/deps.py#L116-L163))

```python
async def get_current_user(session: SessionDep, token: TokenDep) -> User:
    try:
        # Decode JWT token
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[security.ALGORITHM])
        token_data = TokenPayload(**payload)
    except (InvalidTokenError, ValidationError):
        # ← This raises 403 "Could not validate credentials"
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Could not validate credentials",
        )
```

### Frontend Login ([frontend/src/hooks/useAuth.ts:30-59](frontend/src/hooks/useAuth.ts#L30-L59))

```typescript
login: async (email: string, password: string) => {
  const tokenResponse = await apiLogin(email, password)

  // Store tokens (Step that might be failing)
  localStorage.setItem('access_token', tokenResponse.access_token)
  if (tokenResponse.refresh_token) {
    localStorage.setItem('refresh_token', tokenResponse.refresh_token)
  }

  // Fetch user profile
  const user = await getCurrentUser()

  set({ user, isAuthenticated: true })
}
```

### Frontend API Client ([frontend/src/api/client.ts:50-64](frontend/src/api/client.ts#L50-L64))

```typescript
// Request interceptor to add auth token
apiClient.interceptors.request.use((config) => {
  // Get token from localStorage
  const token = localStorage.getItem('access_token')

  if (token && config.headers) {
    // Attach to request (this must happen for auth to work)
    config.headers.Authorization = `Bearer ${token}`
  }

  return config
})
```

---

## Next Steps

1. **Run the diagnostic scripts above** (Step 1 & 2) in your browser console
2. **Share the output** with me so I can identify the exact issue
3. **Check the Network tab** to see if Authorization header is being sent

The most likely issue is either:
- Token wasn't stored after login (check Step 1)
- Token is expired (check Step 1 "Is Expired?" line)
- Login failed silently and you're not actually authenticated

Once we identify which of these it is, the fix will be straightforward!
