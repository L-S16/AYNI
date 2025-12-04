# Quick Manual Test Checklist - Story 3.2

## ✅ Already Tested (You confirmed working)
- [x] Industry modal appears for first-time user
- [x] Demo company creation works
- [x] Success toast shown
- [x] Modal closes after creation

---

## 🔍 Please Test These Now (5 minutes)

### Test 1: Demo Banner
**URL:** http://localhost:5173/dashboard (after login with demo company)

- [ ] **Banner visible?** Look at the very top of the page - is there a blue info banner?
- [ ] **Shows company name?** Does it say "Estás usando datos de demostración: Demo - [Your Industry]"?
- [ ] **Has link?** Is there a "Crea tu empresa real →" link?
- [ ] **Dismiss works?** Click the X button - does banner disappear?
- [ ] **Reappears on reload?** Refresh page (F5) - does banner come back?

**Screenshot:** Please take a screenshot of the banner if you see it!

---

### Test 2: Demo Badge
**URL:** http://localhost:5173/dashboard

- [ ] **Badge visible?** Next to your company name, is there a yellow "DEMO" badge?
- [ ] **Correct styling?** Is it yellow background with an icon?

**Screenshot:** Take a screenshot showing the badge!

---

### Test 3: Upload Page Restrictions
**URL:** http://localhost:5173/upload

- [ ] **Page loads?** Navigate to the upload page
- [ ] **Upload disabled?** Is the upload area grayed out or disabled?
- [ ] **Message visible?** Do you see text about "cuenta de demostración"?
- [ ] **Link to create real company?** Is there a link to create a real company?

**Screenshot:** Capture the upload page with restrictions!

---

### Test 4: Database Check
**Run this command:**

```bash
cd backend
uv run python3 -c "
from sqlmodel import Session, select
from app.core.db import engine
from app.models import Transaction, Company, User

with Session(engine) as session:
    # Find your demo company
    company = session.exec(
        select(Company).where(Company.is_demo == True)
    ).first()

    if company:
        print(f'✅ Demo Company Found:')
        print(f'   Name: {company.name}')
        print(f'   Industry: {company.industry}')
        print(f'   is_demo: {company.is_demo}')

        # Count transactions
        tx_count = len(session.exec(
            select(Transaction).where(Transaction.company_id == company.id)
        ).all())
        print(f'   Transactions: {tx_count:,}')

        if tx_count >= 9000:
            print(f'   ✅ Transaction generation successful!')
        else:
            print(f'   ⚠️  Expected ~10,000, got {tx_count:,}')
            print(f'   Note: Background task may still be processing...')
    else:
        print('❌ No demo company found')

    # Check user flag
    user = session.exec(
        select(User).where(User.email == 'khujta@gmail.com')
    ).first()
    if user:
        print(f'\\n✅ User Found:')
        print(f'   Email: {user.email}')
        print(f'   demo_created: {user.demo_created}')
"
```

**Expected output:**
```
✅ Demo Company Found:
   Name: Demo - Restaurant
   Industry: Restaurant
   is_demo: True
   Transactions: 10,000
   ✅ Transaction generation successful!

✅ User Found:
   Email: khujta@gmail.com
   demo_created: True
```

- [ ] **Demo company exists?**
- [ ] **Has is_demo=True?**
- [ ] **User has demo_created=True?**
- [ ] **~10,000 transactions?** (may be still processing if less)

---

## Results Template

**Copy this and fill it out:**

```
STORY 3.2 MANUAL TEST RESULTS
=============================

Test 1: Demo Banner
- Banner visible: YES/NO
- Shows company name: YES/NO
- Has link: YES/NO
- Dismiss works: YES/NO
- Reappears on reload: YES/NO
- Screenshot: [paste link or say "attached"]

Test 2: Demo Badge
- Badge visible: YES/NO
- Correct styling: YES/NO
- Screenshot: [paste link or say "attached"]

Test 3: Upload Page
- Page loads: YES/NO
- Upload disabled: YES/NO
- Message visible: YES/NO
- Link present: YES/NO
- Screenshot: [paste link or say "attached"]

Test 4: Database Check
- Demo company exists: YES/NO
- is_demo flag correct: YES/NO
- demo_created flag correct: YES/NO
- Transaction count: [NUMBER]
- All checks passed: YES/NO

OVERALL: PASS/FAIL
Notes: [any issues found]
```

---

## After Testing

Once you've completed this checklist:
1. **Share the results** with me
2. **Attach screenshots** if possible
3. We'll run the automated tests next
4. Then decide if Story 3.2 is ready for code review

**Estimated time:** 5 minutes
