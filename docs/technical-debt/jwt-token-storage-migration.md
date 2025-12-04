# JWT Token Storage Security Migration Plan

**Issue:** JWT tokens currently stored in `localStorage` are vulnerable to XSS attacks
**Severity:** MEDIUM
**Source:** Code Review #2 for Story 3-4 (2025-11-21)
**Target:** Post-MVP Security Enhancement

---

## Current Implementation

**Location:** [frontend/src/store/companyStore.ts:94-98](../../frontend/src/store/companyStore.ts#L94-L98)

```typescript
// CURRENT (INSECURE)
localStorage.setItem('access_token', access_token)
if (refresh_token) {
  localStorage.setItem('refresh_token', refresh_token)
}
```

**Vulnerability:** Both tokens accessible to JavaScript code, making them vulnerable to XSS attacks where malicious scripts can steal tokens and impersonate users.

---

## Migration Strategy

### Phase 1: Move Refresh Token to httpOnly Cookie (Priority: HIGH)

**Timeline:** Post-MVP, before public launch
**Estimated Effort:** 4-6 hours
**Risk Level:** LOW (refresh tokens already designed for cookie storage)

#### Backend Changes
1. **Update `/api/auth/switch` endpoint** (FastAPI)
   ```python
   from fastapi import Response

   @router.post("/switch")
   async def switch_company(company_id: int, response: Response):
       # ... existing logic ...

       # Set httpOnly cookie for refresh token
       response.set_cookie(
           key="refresh_token",
           value=refresh_token,
           httponly=True,  # Not accessible to JavaScript
           secure=True,    # Only sent over HTTPS
           samesite="strict",  # CSRF protection
           max_age=30 * 24 * 60 * 60  # 30 days
       )

       # Return only access_token in response body
       return {"access_token": access_token}
   ```

2. **Update `/api/auth/login` endpoint** (same pattern)
3. **Update `/api/auth/refresh` endpoint** to read refresh token from cookie:
   ```python
   from fastapi import Request

   @router.post("/refresh")
   async def refresh_token(request: Request):
       refresh_token = request.cookies.get("refresh_token")
       if not refresh_token:
           raise HTTPException(status_code=401, detail="No refresh token")
       # ... validate and issue new tokens ...
   ```

#### Frontend Changes
1. **Update `companyStore.ts`** to NOT store refresh_token in localStorage:
   ```typescript
   switchCompany: async (companyId: number) => {
     const response = await apiClient.post('/auth/switch', { company_id: companyId })
     const { access_token } = response.data.data

     // Only store access_token (refresh_token now in httpOnly cookie)
     localStorage.setItem('access_token', access_token)
     // Remove this line: localStorage.setItem('refresh_token', refresh_token)
   }
   ```

2. **Update axios interceptor** to send cookies automatically:
   ```typescript
   // In api/client.ts
   apiClient.defaults.withCredentials = true  // Send cookies with requests
   ```

#### Testing Checklist
- [ ] Login flow sets httpOnly cookie correctly
- [ ] Company switch flow sets httpOnly cookie correctly
- [ ] Token refresh reads from cookie (not localStorage)
- [ ] Cookies only sent over HTTPS in production
- [ ] XSS attack cannot access refresh_token via `document.cookie`

---

### Phase 2: Move Access Token to Memory-Only Storage (Priority: MEDIUM)

**Timeline:** Post-MVP + 2-4 weeks
**Estimated Effort:** 8-12 hours
**Risk Level:** MEDIUM (affects session persistence, UX consideration)

#### Rationale
- Access tokens in localStorage still vulnerable to XSS
- Best practice: Keep access tokens in memory only (lost on page refresh)
- Automatic refresh using httpOnly refresh_token cookie

#### Implementation
1. **Update `companyStore.ts`** to NOT persist access_token:
   ```typescript
   import { create } from 'zustand'
   // Remove: import { persist } from 'zustand/middleware'

   export const useCompanyStore = create<CompanyState>((set, get) => ({
     accessToken: null,  // In-memory only
     selectedCompanyId: localStorage.getItem('selected_company_id'),  // Still persist this

     switchCompany: async (companyId: number) => {
       const response = await apiClient.post('/auth/switch', { company_id: companyId })
       const { access_token } = response.data.data

       // Store in memory only
       set({ accessToken: access_token, selectedCompanyId: companyId })

       // Persist company preference (not sensitive)
       localStorage.setItem('selected_company_id', companyId.toString())
     }
   }))
   ```

2. **Update axios interceptor** to refresh token on 401:
   ```typescript
   apiClient.interceptors.response.use(
     response => response,
     async error => {
       if (error.response?.status === 401 && !error.config._retry) {
         error.config._retry = true

         // Attempt silent refresh using httpOnly cookie
         try {
           const { data } = await apiClient.post('/auth/refresh')
           useCompanyStore.getState().set({ accessToken: data.access_token })
           error.config.headers.Authorization = `Bearer ${data.access_token}`
           return apiClient(error.config)
         } catch (refreshError) {
           // Redirect to login
           window.location.href = '/login'
         }
       }
       return Promise.reject(error)
     }
   )
   ```

3. **Add silent refresh on app initialization**:
   ```typescript
   // In App.tsx or main.tsx
   useEffect(() => {
     const initAuth = async () => {
       try {
         const { data } = await apiClient.post('/auth/refresh')
         useCompanyStore.getState().set({ accessToken: data.access_token })
       } catch {
         // No valid refresh token, stay logged out
       }
     }
     initAuth()
   }, [])
   ```

#### UX Consideration
- **Trade-off:** Users lose session on page refresh (must silently re-authenticate)
- **Mitigation:** Automatic silent refresh makes this transparent
- **Fallback:** If silent refresh fails (e.g., expired refresh token), redirect to login

#### Testing Checklist
- [ ] Page refresh triggers silent token refresh
- [ ] Silent refresh succeeds when refresh_token cookie valid
- [ ] Silent refresh fails gracefully when refresh_token expired
- [ ] User session preserved across page refreshes (via silent refresh)
- [ ] XSS attack cannot access access_token (not in localStorage or cookies)

---

### Phase 3: Enhanced Security Measures (Priority: LOW)

**Timeline:** Post-MVP + 6-8 weeks
**Estimated Effort:** 4-6 hours

#### Token Rotation
- Rotate refresh token on each use (issue new refresh_token with each refresh)
- Invalidate old refresh_token after use (prevents replay attacks)

#### CSRF Protection
- Add CSRF token validation for state-changing endpoints
- Already partially mitigated by `samesite="strict"` cookie attribute

#### Content Security Policy (CSP)
- Add CSP headers to prevent inline script execution
- Reduces XSS attack surface

---

## Security Benefits

| Aspect | Current (localStorage) | Phase 1 (httpOnly) | Phase 2 (Memory) |
|--------|----------------------|-------------------|------------------|
| **Refresh Token XSS Vulnerability** | HIGH | NONE | NONE |
| **Access Token XSS Vulnerability** | HIGH | HIGH | LOW |
| **Session Persistence** | Permanent | Permanent | Automatic (via refresh) |
| **CSRF Protection** | None | Cookie `samesite` | Cookie `samesite` |

---

## References

- [OWASP JWT Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_for_Java_Cheat_Sheet.html)
- [RFC 6749 - OAuth 2.0](https://datatracker.ietf.org/doc/html/rfc6749) (Section 10.3: Refresh Tokens)
- [OWASP XSS Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html)

---

## Rollout Plan

1. **Pre-MVP:** Add TODO comments linking to this plan
2. **Post-MVP Week 1-2:** Implement Phase 1 (httpOnly refresh token)
3. **Post-MVP Week 3-6:** Implement Phase 2 (memory-only access token)
4. **Post-MVP Week 7-10:** Implement Phase 3 (token rotation, CSP)

---

**Owner:** TBD (assign during post-MVP planning)
**Tracking:** Link to technical debt backlog issue (create post-MVP)
