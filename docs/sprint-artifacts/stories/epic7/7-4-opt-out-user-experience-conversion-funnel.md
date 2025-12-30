# Story 7.4: Opt-Out User Experience & Conversion Funnel

Status: drafted

## Story

As an **opt-out user viewing the dashboard**,
I want **to see what benchmarking features I'm missing with clear calls-to-action**,
so that **I understand the value of opting in and can easily change my preference**.

## Background

This story implements the degraded experience for users who haven't opted into benchmarking, along with conversion funnel tracking to optimize opt-in rates. Opt-out users see greyed-out comparison indicators with "Opt-in to unlock" tooltips, encouraging participation while respecting their choice.

**Key dependencies:**
- Story 7-2 (Opt-In/Opt-Out) provides opt_in_benchmarking flag and toggle
- Story 7-3 (Percentile Ranking) provides the full benchmarking UI to contrast against
- Epic 6 PerformanceIndexCard component available

**PRD Requirements Implemented:**
- FR6.30-6.48: Opt-in conversion, re-engagement

## Acceptance Criteria

1. **AC1 (Greyed-Out Indicators):** Given a company has opt_in_benchmarking = FALSE, When they view the dashboard, Then:
   - Percentile ranking section shows greyed-out placeholder
   - Sector comparison data is hidden
   - Visual treatment: 50% opacity, blur effect on numbers

2. **AC2 (Opt-In Tooltips):** Given greyed-out benchmarking features are displayed, When user hovers over them, Then:
   - Tooltip shows: "Opt-in to unlock sector comparisons"
   - Tooltip includes small star icon (⭐)
   - Tooltip is dismissible

3. **AC3 (Basic Averages Visible):** Given a user is opted-out, When viewing dashboard, Then:
   - Basic sector averages ARE visible (avg_revenue only)
   - Message: "You're viewing limited sector data"
   - Percentile rankings and detailed comparisons hidden

4. **AC4 (Percentile Hidden):** Given a user is opted-out, When the PerformanceIndexCard renders, Then:
   - Percentile value is NOT displayed
   - Tier badge is NOT displayed
   - Placeholder shows: "Participa para ver tu ranking"

5. **AC5 (Settings Toggle):** Given a user wants to change opt-in status, When they visit Settings > Privacy, Then:
   - Toggle for "Sector Benchmarking Participation" is visible
   - Current state is clearly shown
   - Change takes effect immediately (no page reload)

## Tasks / Subtasks

- [ ] Task 1: Opt-out dashboard state (AC: #1, #4)
  - [ ] 1.1: Create OptOutBenchmarkingPlaceholder.tsx component
  - [ ] 1.2: Add greyed-out visual treatment (opacity, blur)
  - [ ] 1.3: Display placeholder text in Spanish
  - [ ] 1.4: Integrate into PerformanceIndexCard for opt-out users

- [ ] Task 2: Tooltip component (AC: #2)
  - [ ] 2.1: Create OptInPromptTooltip.tsx component
  - [ ] 2.2: Add star icon and message
  - [ ] 2.3: Make tooltip appear on hover
  - [ ] 2.4: Add click handler to navigate to settings

- [ ] Task 3: Basic averages display (AC: #3)
  - [ ] 3.1: Create LimitedSectorData.tsx component
  - [ ] 3.2: Show only avg_revenue (no percentiles, no detailed breakdown)
  - [ ] 3.3: Add "limited data" message
  - [ ] 3.4: Add "Opt-in for full insights" CTA button

- [ ] Task 4: PerformanceIndexCard conditional rendering (AC: #1, #4)
  - [ ] 4.1: Add opt_in_benchmarking check to card
  - [ ] 4.2: Render OptOutBenchmarkingPlaceholder when opt-out
  - [ ] 4.3: Render full percentile display when opt-in
  - [ ] 4.4: Smooth transition when status changes

- [ ] Task 5: Settings page toggle (AC: #5)
  - [ ] 5.1: Add "Sector Benchmarking Participation" section to Settings
  - [ ] 5.2: Display current opt-in status
  - [ ] 5.3: Connect toggle to PUT /companies/{id}/benchmarking
  - [ ] 5.4: Show success toast on change
  - [ ] 5.5: Invalidate dashboard queries on toggle change

- [ ] Task 6: Conversion tracking (future analytics)
  - [ ] 6.1: Add analytics event: "benchmarking_opt_in_prompt_viewed"
  - [ ] 6.2: Add analytics event: "benchmarking_opt_in_prompt_clicked"
  - [ ] 6.3: Add analytics event: "benchmarking_opt_in_changed"
  - [ ] 6.4: Track source (dashboard vs settings)

- [ ] Task 7: Unit tests - Frontend (AC: #1, #2, #3, #4)
  - [ ] 7.1: Test OptOutBenchmarkingPlaceholder renders correctly
  - [ ] 7.2: Test tooltip appears on hover
  - [ ] 7.3: Test LimitedSectorData shows only avg_revenue
  - [ ] 7.4: Test PerformanceIndexCard conditional rendering
  - [ ] 7.5: Test settings toggle changes state

- [ ] Task 8: E2E tests (AC: #1, #5)
  - [ ] 8.1: Test opt-out user sees greyed-out benchmarking
  - [ ] 8.2: Test opt-in via settings enables full features
  - [ ] 8.3: Test tooltip interaction

## Dev Notes

### Implementation Approach

**Conditional Rendering Pattern:**
```tsx
const PerformanceIndexCard: React.FC<Props> = ({ companyData }) => {
  const { data: percentile } = usePercentile(companyData.id);

  if (!companyData.opt_in_benchmarking) {
    return (
      <Card>
        <OptOutBenchmarkingPlaceholder
          onOptInClick={() => navigate('/settings/privacy')}
        />
      </Card>
    );
  }

  return (
    <Card>
      <PercentileDisplay data={percentile} />
      {/* ... full benchmarking UI */}
    </Card>
  );
};
```

**Placeholder Component:**
```tsx
const OptOutBenchmarkingPlaceholder: React.FC<Props> = ({ onOptInClick }) => {
  return (
    <div className="opacity-50 blur-sm relative">
      {/* Greyed-out mock data */}
      <div className="text-6xl font-bold text-gray-400">--</div>
      <div className="text-sm text-gray-400">percentil</div>

      {/* Overlay CTA */}
      <div className="absolute inset-0 flex items-center justify-center bg-black/10">
        <button
          onClick={onOptInClick}
          className="bg-primary text-white px-4 py-2 rounded"
        >
          Participa para ver tu ranking ⭐
        </button>
      </div>
    </div>
  );
};
```

### Project Structure Notes

**Files to create:**
- `frontend/src/components/dashboard/OptOutBenchmarkingPlaceholder.tsx`
- `frontend/src/components/dashboard/OptInPromptTooltip.tsx`
- `frontend/src/components/dashboard/LimitedSectorData.tsx`

**Files to modify:**
- `frontend/src/components/dashboard/PerformanceIndexCard.tsx` - Conditional rendering
- `frontend/src/components/settings/CompanySettings.tsx` - Add benchmarking toggle

### Team Standards Compliance

- **Testing priority:** MEDIUM (UX enhancement)
- **Definition of Done:** Opt-out experience polished, Spanish text complete
- **Code Review checklist:** Accessibility verified (tooltips accessible)

### References

- [Source: docs/sprint-artifacts/tech-spec-epic-7.md#Story-7-4] - Acceptance criteria AC21-AC25
- [Source: docs/sprint-artifacts/tech-spec-epic-7.md#Workflows-3] - Dashboard percentile display workflow
- [Source: docs/team-standards.md#Chilean-Localization] - Spanish content standards

## Dev Agent Record

### Context Reference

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
