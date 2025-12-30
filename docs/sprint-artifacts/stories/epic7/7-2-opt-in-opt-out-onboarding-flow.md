# Story 7.2: Opt-In/Opt-Out Onboarding Flow

Status: drafted

## Story

As a **new user creating a company**,
I want **to opt-in to benchmarking during onboarding with a clear value proposition**,
so that **I can unlock competitive insights from day one while understanding how my data is protected**.

## Background

This story implements the user consent mechanism for cross-tenant benchmarking. The opt-in step is added to the company creation flow with a clear value proposition ("See how you compare to 500+ similar businesses") and privacy explanation. Default is opt-in (recommended) but users can opt-out at any time.

**Key dependencies:**
- Story 7-1 (K-Anonymity Aggregation) provides the aggregation infrastructure
- Epic 3 company creation flow exists and works
- Settings page from Story 3-5 available for opt-in toggle

**PRD Requirements Implemented:**
- FR6.13-6.19: Opt-in incentive model

## Acceptance Criteria

1. **AC1 (Onboarding Step):** Given a user is creating a new company, When they reach the benchmarking step (after basic company info), Then they see a dedicated opt-in step with value proposition and toggle.

2. **AC2 (Default Toggle State):** Given the benchmarking opt-in step is displayed, When it first renders, Then:
   - Toggle is ON by default (opt-in recommended)
   - Value proposition text: "See how you compare to 500+ similar businesses"
   - Clear labeling: "Participate in sector benchmarking"

3. **AC3 (Privacy Modal):** Given the opt-in step is displayed, When the user clicks "How we protect your data" link, Then:
   - A modal opens explaining k-anonymity protection
   - Explains data is aggregated, never individual
   - Mentions Chilean Law 19.628 compliance
   - Has "Got it" button to dismiss

4. **AC4 (Persistence):** Given the user completes onboarding, When company is created, Then:
   - `opt_in_benchmarking` value is saved to companies table
   - Value matches the toggle state (true/false)
   - Can be verified via GET /companies/{id} response

5. **AC5 (API Endpoint):** Given a company exists, When PUT /api/v1/companies/{id}/benchmarking is called with `{"opt_in_benchmarking": true/false}`, Then:
   - The opt-in status is updated in database
   - Response includes company_id, opt_in_benchmarking, updated_at
   - HTTP 200 returned on success

6. **AC6 (RBAC Enforcement):** Given a user with viewer/analyst role, When they attempt to change opt-in status, Then:
   - HTTP 403 Forbidden is returned
   - Only owner/manager roles can modify opt-in status

## Tasks / Subtasks

- [ ] Task 1: Backend API endpoint (AC: #5, #6)
  - [ ] 1.1: Create PUT /api/v1/companies/{company_id}/benchmarking endpoint
  - [ ] 1.2: Implement BenchmarkingOptInRequest schema (opt_in_benchmarking: bool)
  - [ ] 1.3: Implement BenchmarkingOptInResponse schema (company_id, opt_in_benchmarking, updated_at)
  - [ ] 1.4: Add RBAC check: require owner or manager role
  - [ ] 1.5: Update company record in database
  - [ ] 1.6: Add rate limiting (per-company)

- [ ] Task 2: Company schema extension (AC: #4)
  - [ ] 2.1: Add opt_in_benchmarking to CompanyResponse schema
  - [ ] 2.2: Ensure GET /companies/{id} includes opt_in_benchmarking field
  - [ ] 2.3: Add to company creation request schema (optional, defaults to true)

- [ ] Task 3: Frontend onboarding step (AC: #1, #2)
  - [ ] 3.1: Create BenchmarkingOptInStep.tsx component
  - [ ] 3.2: Add toggle control with ON default state
  - [ ] 3.3: Add value proposition text and icon
  - [ ] 3.4: Integrate into company creation wizard (after basic info step)
  - [ ] 3.5: Style with existing Tailwind design system

- [ ] Task 4: Privacy modal component (AC: #3)
  - [ ] 4.1: Create BenchmarkingPrivacyModal.tsx component
  - [ ] 4.2: Add k-anonymity explanation content (Spanish)
  - [ ] 4.3: Add Chilean Law 19.628 reference
  - [ ] 4.4: Add "Got it" dismiss button
  - [ ] 4.5: Trigger from "How we protect your data" link

- [ ] Task 5: Settings page integration (AC: #5)
  - [ ] 5.1: Add benchmarking toggle to company settings page
  - [ ] 5.2: Use PUT /companies/{id}/benchmarking endpoint
  - [ ] 5.3: Show current opt-in status
  - [ ] 5.4: Disable toggle for non-owner/manager users

- [ ] Task 6: API client functions (AC: #5)
  - [ ] 6.1: Add updateBenchmarkingOptIn() to frontend API client
  - [ ] 6.2: Add TypeScript types for request/response
  - [ ] 6.3: Handle error responses (403, 404)

- [ ] Task 7: Unit tests - Backend (AC: #5, #6)
  - [ ] 7.1: Test PUT endpoint success (owner role)
  - [ ] 7.2: Test PUT endpoint success (manager role)
  - [ ] 7.3: Test PUT endpoint 403 (viewer role)
  - [ ] 7.4: Test PUT endpoint 403 (analyst role)
  - [ ] 7.5: Test PUT endpoint 404 (company not found)

- [ ] Task 8: Unit tests - Frontend (AC: #1, #2, #3)
  - [ ] 8.1: Test BenchmarkingOptInStep renders with toggle ON
  - [ ] 8.2: Test toggle state change
  - [ ] 8.3: Test privacy modal opens on link click
  - [ ] 8.4: Test privacy modal dismisses on button click
  - [ ] 8.5: Test value proposition text displayed

- [ ] Task 9: E2E tests (AC: #1, #4)
  - [ ] 9.1: Test full onboarding flow with opt-in
  - [ ] 9.2: Test full onboarding flow with opt-out
  - [ ] 9.3: Test settings page toggle change

## Dev Notes

### Implementation Approach

**Onboarding Integration:**
The BenchmarkingOptInStep component slots into the existing company creation wizard between basic company info and completion.

```tsx
// Company creation wizard steps
const WIZARD_STEPS = [
  { id: 'basic-info', component: BasicInfoStep },
  { id: 'benchmarking', component: BenchmarkingOptInStep },  // NEW
  { id: 'complete', component: CompletionStep }
];
```

**Privacy Modal Content (Spanish):**
```
## Cómo Protegemos tu Información

Tu privacidad es nuestra prioridad. Al participar en el benchmarking:

• **Datos Agregados:** Solo usamos promedios del sector, nunca datos individuales
• **K-Anonimato:** Se requieren mínimo 5 empresas por sector para mostrar comparaciones
• **Ley 19.628:** Cumplimos con la Ley de Protección de Datos de Chile
• **Control Total:** Puedes desactivar el benchmarking en cualquier momento

[Entendido]
```

### Project Structure Notes

**Files to create:**
- `frontend/src/components/onboarding/BenchmarkingOptInStep.tsx`
- `frontend/src/components/onboarding/BenchmarkingPrivacyModal.tsx`
- `frontend/src/components/onboarding/__tests__/BenchmarkingOptInStep.test.tsx`
- `backend/app/api/v1/endpoints/benchmarking.py`

**Files to modify:**
- `frontend/src/components/company/CompanyCreationWizard.tsx` - Add step
- `frontend/src/components/settings/CompanySettings.tsx` - Add toggle
- `frontend/src/api/companies.ts` - Add API function
- `backend/app/api/v1/api.py` - Register benchmarking router

### Team Standards Compliance

- **Testing priority:** HIGH (user consent flow)
- **Definition of Done:** RBAC tested, Spanish localization complete
- **Code Review checklist:** RBAC permissions verified, privacy content reviewed

### References

- [Source: docs/sprint-artifacts/tech-spec-epic-7.md#Story-7-2] - Acceptance criteria AC9-AC14
- [Source: docs/sprint-artifacts/tech-spec-epic-7.md#Workflows-2] - Opt-in workflow diagram
- [Source: docs/architecture.md#RBAC] - Role-based access control patterns
- [Source: docs/team-standards.md#Chilean-Localization] - Spanish content standards

## Dev Agent Record

### Context Reference

<!-- Path(s) to story context XML will be added here by context workflow -->

### Agent Model Used

{{agent_model_name_version}}

### Debug Log References

### Completion Notes List

### File List

---

## Change Log

| Date | Author | Change |
|------|--------|--------|
| 2025-12-29 | SM Agent (Claude Opus 4.5) | Story drafted from tech-spec-epic-7.md |
