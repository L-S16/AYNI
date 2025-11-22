# Story 3.6 Testing Guide

## Manual Testing Checklist

### Setup
- [ ] Backend running on http://localhost:8000
- [ ] Frontend running on http://localhost:5173
- [ ] Database accessible
- [ ] User account created

### Test Case 1: Company-Level View (AC#1, AC#6)
**Goal:** Verify location breakdown panel displays for multi-location companies

1. Login and navigate to dashboard
2. Ensure company has 2+ locations (use demo company or create locations)
3. **Expected Results:**
   - ✅ See "Rendimiento por Ubicación" panel
   - ✅ See cards for each location (2-3 columns on desktop)
   - ✅ Primary location has "Principal" badge
   - ✅ Each card shows: revenue, transactions, average, growth %
   - ✅ Revenue formatted as Chilean pesos (e.g., "$2.500.000")
   - ✅ Growth indicator shows arrow (↑ green or ↓ red)

**Screenshot Location:** `docs/screenshots/3-6-company-level-view.png`

### Test Case 2: Location Drill-Down (AC#2, AC#4)
**Goal:** Verify clicking location card filters dashboard

1. From company-level view, click on any location card (e.g., "Casa Matriz")
2. **Expected Results:**
   - ✅ URL updates to include `?location_id=X`
   - ✅ Breadcrumb appears: "Dashboard > [Company Name] > [Location Name]"
   - ✅ Location breakdown panel disappears
   - ✅ Dashboard shows metrics filtered to that location only
   - ✅ "Ver Todas las Ubicaciones" button appears

3. Refresh the page (F5)
4. **Expected Results:**
   - ✅ URL still has `location_id` parameter
   - ✅ Dashboard still shows filtered location view
   - ✅ Breadcrumb still shows correct location

### Test Case 3: Return to Company View (AC#5)
**Goal:** Verify navigation back to company-level view

**Method 1: Click "Ver Todas las Ubicaciones" button**
1. While in location-filtered view, click "Ver Todas las Ubicaciones"
2. **Expected Results:**
   - ✅ URL updates to remove `location_id` parameter
   - ✅ Location breakdown panel reappears
   - ✅ Breadcrumb simplifies to just "Dashboard"
   - ✅ All location cards visible again

**Method 2: Click breadcrumb links**
1. While in location-filtered view, click "Dashboard" in breadcrumb
2. **Expected Results:** Same as Method 1

**Method 3: Browser back button**
1. Drill into location, then click browser back button
2. **Expected Results:** Returns to company view with all locations

### Test Case 4: Single-Location Company (AC#3)
**Goal:** Verify simplified UI for single-location companies

1. Switch to or create a company with only 1 location
2. Navigate to dashboard
3. **Expected Results:**
   - ✅ Location breakdown panel does NOT appear
   - ✅ Dashboard shows company metrics directly
   - ✅ No breadcrumb navigation needed
   - ✅ No location filtering options

### Test Case 5: Demo Company Support (AC#7)
**Goal:** Verify demo companies work correctly

1. Create a demo company (select any industry)
2. Navigate to dashboard
3. **Expected Results:**
   - ✅ Location breakdown panel shows 3 locations:
     - "Demo - [Industry] - Casa Matriz" (Primary)
     - "Demo - [Industry] - Sucursal 1"
     - "Demo - [Industry] - Sucursal 2"
   - ✅ Each location has mock metrics
   - ✅ Can drill into each demo location
   - ✅ Demo banner still visible throughout

### Test Case 6: URL State Sharing (AC#4)
**Goal:** Verify URLs can be bookmarked/shared

1. Drill into a location (e.g., Casa Matriz with ID 5)
2. Copy the URL (e.g., `http://localhost:5173/dashboard?company_id=123&location_id=5`)
3. Open a new browser tab
4. Paste the URL and navigate
5. **Expected Results:**
   - ✅ Dashboard loads directly in location-filtered view
   - ✅ Correct location shown in breadcrumb
   - ✅ Metrics filtered to that location

### Test Case 7: Responsive Design
**Goal:** Verify mobile/tablet layouts

1. Open browser DevTools (F12)
2. Toggle device toolbar (mobile view)
3. Test at different breakpoints:
   - Mobile (375px): 1 column
   - Tablet (768px): 2 columns
   - Desktop (1024px+): 3 columns

### Test Case 8: Error Handling
**Goal:** Verify graceful error handling

1. Try invalid location_id: `?location_id=99999`
2. **Expected Results:**
   - ✅ Shows error message or redirects to company view
   - ✅ No crash/blank screen

---

## Automated Testing

### Backend Tests (7 tests)

```bash
cd backend
uv run pytest tests/api/test_dashboard_analytics.py -v
```

**Expected Output:**
```
tests/api/test_dashboard_analytics.py::test_dashboard_company_level_multi_location PASSED
tests/api/test_dashboard_analytics.py::test_dashboard_location_level_filtered PASSED
tests/api/test_dashboard_analytics.py::test_dashboard_single_location_company PASSED
tests/api/test_dashboard_analytics.py::test_dashboard_invalid_location_id PASSED
tests/api/test_dashboard_analytics.py::test_dashboard_demo_company_support PASSED
tests/api/test_dashboard_analytics.py::test_dashboard_url_state_persistence PASSED
tests/api/test_dashboard_analytics.py::test_dashboard_company_level_multi_location PASSED

============================== 7 passed ==============================
```

### Frontend Component Tests (22 tests)

```bash
cd frontend
npm test -- LocationCard
npm test -- LocationBreakdownPanel
npm test -- DashboardBreadcrumb
```

**Expected Output:**
```
 ✓ src/components/dashboard/__tests__/LocationCard.test.tsx (9 tests)
 ✓ src/components/dashboard/__tests__/LocationBreakdownPanel.test.tsx (6 tests)
 ✓ src/components/dashboard/__tests__/DashboardBreadcrumb.test.tsx (7 tests)

Test Files  3 passed (3)
     Tests  22 passed (22)
```

### E2E Tests (9 tests)

```bash
cd frontend
npx playwright test e2e/dashboard-locations.spec.ts --headed
```

**Expected Output:**
```
Running 9 tests using 1 worker

  ✓ Multi-Location Dashboard View Toggle > AC#1: Should display location breakdown panel (3.2s)
  ✓ Multi-Location Dashboard View Toggle > AC#2: Should filter dashboard when clicking location card (2.8s)
  ✓ Multi-Location Dashboard View Toggle > AC#4: Should persist location_id in URL (3.5s)
  ✓ Multi-Location Dashboard View Toggle > AC#5: Should return to company view when clicking breadcrumb (2.9s)
  ✓ Multi-Location Dashboard View Toggle > AC#3: Should NOT show location breakdown for single-location (2.1s)
  ✓ Multi-Location Dashboard View Toggle > AC#6: Should display location metrics correctly (2.3s)
  ✓ Multi-Location Dashboard View Toggle > AC#7: Should support demo company with 3 locations (3.4s)
  ✓ Multi-Location Dashboard View Toggle > Performance: Dashboard loads in <2s (1.8s)
  ✓ Multi-Location Dashboard View Toggle > Browser navigation: Back/forward buttons work (3.1s)

  9 passed (25.1s)
```

### Run All Tests Together

```bash
# Backend
cd backend && uv run pytest tests/api/test_dashboard_analytics.py -v

# Frontend (component + E2E)
cd frontend && npm test && npx playwright test e2e/dashboard-locations.spec.ts
```

---

## Quick Smoke Test Script

For a fast verification that everything works:

```bash
# Create this script as: scripts/test-story-3-6.sh
#!/bin/bash

echo "🧪 Testing Story 3.6: Multi-Location Dashboard View Toggle"
echo ""

echo "✅ Step 1: Backend tests..."
cd backend && uv run pytest tests/api/test_dashboard_analytics.py -v --tb=short || exit 1

echo ""
echo "✅ Step 2: Frontend component tests..."
cd ../frontend && npm test -- --run LocationCard LocationBreakdownPanel DashboardBreadcrumb || exit 1

echo ""
echo "✅ Step 3: E2E tests..."
npx playwright test e2e/dashboard-locations.spec.ts || exit 1

echo ""
echo "🎉 All tests passed! Story 3.6 is working correctly."
```

```bash
chmod +x scripts/test-story-3-6.sh
./scripts/test-story-3-6.sh
```

---

## API Testing with curl

Test the backend endpoint directly:

```bash
# 1. Get auth token (replace with your test user)
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/login/access-token \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=test@example.com&password=testpass" \
  | jq -r '.access_token')

# 2. Test company-level view
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8000/api/v1/analytics/dashboard?company_id=1" \
  | jq

# Expected: location_breakdown array with 2+ locations

# 3. Test location-level view
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8000/api/v1/analytics/dashboard?company_id=1&location_id=5" \
  | jq

# Expected: location_breakdown is null, location_id=5, location_name present
```

---

## Troubleshooting

### Issue: "Location breakdown panel not showing"
**Solution:**
- Check location count >= 2
- Verify dashboard data loads: Open DevTools > Network > Check `/analytics/dashboard` response

### Issue: "URL not updating when clicking location"
**Solution:**
- Check browser console for errors
- Verify React Router is configured correctly
- Check `useSearchParams` hook is working

### Issue: "Tests failing"
**Solution:**
- Ensure database is clean: `uv run pytest --create-db`
- Check backend is running for E2E tests
- Run tests individually to isolate failures

### Issue: "Mock data not showing"
**Solution:**
- This is expected - Epic 5 will add real data
- Verify mock values are returned from service layer
- Check backend logs for errors

---

## Success Criteria

**Story 3.6 is working correctly when:**
- ✅ All 7 backend tests pass
- ✅ All 22 component tests pass
- ✅ All 9 E2E tests pass
- ✅ Manual testing checklist 100% complete
- ✅ All 7 Acceptance Criteria validated
- ✅ No console errors in browser
- ✅ No TypeScript compilation errors
