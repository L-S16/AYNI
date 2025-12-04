# Manual Testing Guide - Story 3.2: Demo Company Auto-Creation

## Test Status: ✅ Basic Flow Working

**Last tested:** 2025-11-20
**Tester:** User (khujta@gmail.com)
**Result:** Industry modal shown, demo company created successfully

---

## Test Scenarios

### ✅ Scenario 1: First-Time User - Industry Modal Shows
**Status:** PASSED (just tested)

**Steps:**
1. Register new user OR delete existing company for test user
2. Login with credentials
3. Navigate to `/dashboard`

**Expected:**
- Industry selection modal appears automatically
- 5 industry options visible: Restaurant, Distributor, Clothing, Electronics, Medical
- Each has icon, name, and description
- "Create Demo Company" button disabled until selection
- "Create real company later" link visible

**Actual Result:** ✅ Modal appeared, all elements present

---

### ✅ Scenario 2: Create Demo Company
**Status:** PASSED (just tested)

**Steps:**
1. Select an industry (e.g., Restaurant)
2. Click "Create Demo Company"

**Expected:**
- Loading state shown on button
- Success toast: "Empresa demo creada exitosamente"
- Modal closes automatically
- Dashboard shows demo company info
- Demo banner appears at top
- Yellow "DEMO" badge visible next to company name

**Actual Result:** ✅ Demo company created successfully

---

### ⏳ Scenario 3: Demo Banner Behavior
**Status:** NEEDS TESTING

**Steps:**
1. After creating demo company, observe banner at top
2. Click X button to dismiss banner
3. Reload page

**Expected:**
- Banner shows: "Estás usando datos de demostración: [Company Name]"
- "Create real company →" link visible
- After dismissing, banner stays hidden for current session
- After browser refresh, banner reappears (sessionStorage, not localStorage)

**Test this:**
- [ ] Banner visible after demo creation?
- [ ] Dismiss button works?
- [ ] Banner hidden after dismiss?
- [ ] Banner reappears after page reload?

---

### ⏳ Scenario 4: Demo Indicator Badge
**Status:** NEEDS TESTING

**Steps:**
1. Look at company name in dashboard
2. Check if yellow "DEMO" badge appears next to name

**Expected:**
- Yellow badge with "DEMO" text
- Info icon next to text
- Badge appears anywhere company name is shown

**Test this:**
- [ ] Badge visible next to company name?
- [ ] Badge has yellow background?
- [ ] Proper styling (rounded, padded)?

---

### ⏳ Scenario 5: CSV Upload Restriction for Demo
**Status:** NEEDS TESTING

**Steps:**
1. Navigate to `/upload` page
2. Observe upload area

**Expected:**
- Upload area is disabled (grayed out)
- Tooltip or message: "Esta es una cuenta de demostración. No puedes subir archivos CSV."
- Link to "Create real company" visible
- Clear messaging that this is a demo limitation

**Test this:**
- [ ] Upload page accessible?
- [ ] Upload area disabled?
- [ ] Restriction message visible?
- [ ] Link to create real company works?

---

### ⏳ Scenario 6: User with Existing Company - No Modal
**Status:** NEEDS TESTING

**Steps:**
1. Login with user that already has a real company
2. Navigate to `/dashboard`

**Expected:**
- NO industry modal appears
- Dashboard loads normally
- Company info displayed
- No demo banner (if company is not demo)
- No demo badge (if company is not demo)

**Test this:**
- [ ] Create a REAL company (not demo)
- [ ] Logout and login again
- [ ] Dashboard loads without modal?
- [ ] No demo banner/badge for real company?

---

### ⏳ Scenario 7: Close Modal Without Creating Demo
**Status:** NEEDS TESTING

**Steps:**
1. First-time user sees industry modal
2. Click X button or "Create real company later"
3. Observe dashboard state

**Expected:**
- Modal closes
- Dashboard shows empty state OR message about creating company
- User can access navigation
- Can create real company via other flow

**Test this:**
- [ ] X button closes modal?
- [ ] "Create later" button closes modal?
- [ ] Dashboard shows appropriate state?
- [ ] Can navigate to other pages?

---

### ⏳ Scenario 8: Error Handling - Already Created Demo
**Status:** NEEDS TESTING

**Steps:**
1. User who already created demo tries to create another
2. Somehow trigger modal again (via direct API call or bug)
3. Try to create another demo company

**Expected:**
- Error toast: "Demo company already created for this user"
- Modal stays open
- Submit button re-enabled
- User can close modal

**Test this (requires API call):**
```bash
# Get token first by logging in
TOKEN="<your_token>"
curl -X POST "http://localhost:8000/api/v1/demo/create?industry=Restaurant" \
  -H "Authorization: Bearer $TOKEN"
# Should return 400 error
```

---

### ⏳ Scenario 9: Demo Data Verification
**Status:** NEEDS TESTING

**Steps:**
1. After creating demo company
2. Check database for synthetic data
3. Navigate to dashboard/reports (when available)

**Expected:**
- Company has `is_demo=TRUE` in database
- User has `demo_created=TRUE` in database
- Transactions table has 10,000 synthetic records
- Data spans 12 months
- Industry-specific patterns visible

**Test this (database query):**
```sql
SELECT id, name, is_demo FROM companies WHERE is_demo = TRUE;
SELECT id, email, demo_created FROM users WHERE demo_created = TRUE;
SELECT COUNT(*) FROM transactions WHERE company_id = <demo_company_id>;
```

---

## Browser-Based Testing Automation

### Using Playwright (Recommended)

We have Playwright tests that can automate browser testing. Here's what we should add:

**Test File:** `backend/tests/e2e/test_demo_company_flow.py`

**Coverage:**
- ✅ Login flow
- ⏳ Industry modal appearance
- ⏳ Industry selection
- ⏳ Demo company creation
- ⏳ Banner visibility
- ⏳ Demo badge visibility
- ⏳ Upload page restrictions

---

## Quick Manual Test Checklist

**Complete this now:**

1. **Demo Banner Test:**
   - [ ] Is banner visible at top of dashboard?
   - [ ] Does it show your demo company name?
   - [ ] Can you click the X to dismiss it?
   - [ ] After dismissing, reload page - does banner come back?

2. **Demo Badge Test:**
   - [ ] Look at company name in dashboard
   - [ ] Do you see a yellow "DEMO" badge next to it?

3. **Upload Page Test:**
   - [ ] Navigate to http://localhost:5173/upload
   - [ ] Is the upload area disabled/grayed out?
   - [ ] Do you see a message about demo restrictions?

4. **Data Verification:**
   - [ ] Can you run this query to check transactions were created?
   ```bash
   cd backend
   uv run python -c "
   from sqlmodel import Session, select
   from app.core.db import engine
   from app.models import Transaction, Company

   with Session(engine) as session:
       company = session.exec(select(Company).where(Company.is_demo == True)).first()
       if company:
           tx_count = session.exec(select(Transaction).where(Transaction.company_id == company.id)).all()
           print(f'Demo Company: {company.name}')
           print(f'Transaction Count: {len(tx_count)}')
           print(f'Should be ~10,000')
   "
   ```

---

## Automated Test Status

### Unit Tests (Backend)
**File:** `backend/tests/api/test_demo.py`
**Status:** ✅ EXISTS (8 tests)

Run with:
```bash
cd backend
uv run pytest tests/api/test_demo.py -v
```

### Component Tests (Frontend)
**Files:**
- `frontend/src/components/demo/__tests__/IndustrySelectionModal.test.tsx` (8 tests)
- `frontend/src/components/demo/__tests__/DemoBanner.test.tsx` (6 tests)

**Status:** ✅ PASSING (14/14 tests)

Run with:
```bash
cd frontend
npm test -- --run src/components/demo
```

### E2E Tests
**Status:** ⏳ DEFERRED - Task 13 (after code review per workflow)

Should cover:
- Full user flow from login → modal → creation → dashboard
- Banner interactions
- Upload page restrictions
- Cross-browser testing

---

## Known Issues

1. **No E2E tests yet** - Task 13 is explicitly deferred until after code review
2. **Manual testing incomplete** - Several scenarios above need verification
3. **No visual regression tests** - Modal/banner appearance not automatically verified

---

## Next Steps

1. **Complete Manual Test Checklist above** (takes 5 minutes)
2. **Run existing automated tests** to verify backend/frontend
3. **Report any issues found**
4. **After code review approval:** Write E2E tests (Task 13)

---

## Browser Automation Request

You mentioned: "I really would like you to have the ability to navigate in browser and do the test and check"

**Options:**

1. **Playwright Skill** (Available NOW):
   - I can write Playwright scripts that run in headless browser
   - Can test full user flows
   - Captures screenshots
   - Reports pass/fail

2. **Chrome MCP Tool** (Available NOW):
   - I can control your actual Chrome browser
   - Navigate pages
   - Fill forms
   - Click buttons
   - Verify elements

Would you like me to:
- A) Write Playwright E2E tests now (even though Task 13 is deferred)?
- B) Use Chrome MCP to manually test in your browser right now?
- C) Wait for code review approval before E2E tests?

**My recommendation:** Option B - Let me use Chrome MCP to test the demo flow in your browser right now while you watch! This will verify all the scenarios above.
