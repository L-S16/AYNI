# Story 5.6: Hybrid Time Granularity Navigation

Status: done

## Story

As a **business owner analyzing performance**,
I want **flexible navigation between annual, monthly, and daily views with intuitive breadcrumbs and quick-action shortcuts**,
so that **I can seamlessly drill down from yearly trends to daily details and back without losing context**.

## Background

This story implements the hybrid time navigation system that allows users to move between different time granularities (annual → monthly → daily) with full context preservation. The navigation system includes:
- Tab-based view switching (Annual/Monthly/Daily)
- Breadcrumb navigation with non-hierarchical jumping
- Previous/Next period navigation arrows
- Quick action shortcuts (e.g., "Jump to Today", "This Month", "This Year")
- URL state preservation for all navigation actions

**Key dependencies:**
- Story 5-2 (Annual Dashboard Frontend UI) - Annual view navigation
- Story 5-4 (Monthly Dashboard Frontend UI) - Monthly view navigation
- DashboardBreadcrumb component exists with basic structure

**Design Philosophy:**
- **Progressive disclosure**: Start at annual overview, drill down on demand
- **Non-hierarchical jumping**: Users can jump directly to any level from breadcrumb
- **Context preservation**: Navigating up should remember last viewed month/day
- **2-5 minute analysis window**: Quick access to common views

## Acceptance Criteria

1. **AC1 (Time Navigation Tabs):** Given I am on the dashboard, When I view the navigation area, Then I see tabs for:
   - "Anual" (Annual view - default)
   - "Mensual" (Monthly view)
   - "Diario" (Daily view - future, can be placeholder)
   - Active tab is visually highlighted

2. **AC2 (Tab Switching):** Given I click a different time tab, When the view changes, Then:
   - Dashboard updates to selected granularity
   - URL updates with `view={annual|monthly|daily}` parameter
   - Appropriate default period is selected (current year/month/day)
   - Loading state shown during transition

3. **AC3 (Breadcrumb Navigation):** Given I am viewing monthly data for December 2025, When I view the breadcrumb, Then it shows:
   - "Dashboard > 2025 > Diciembre"
   - Each segment is clickable
   - Clicking "Dashboard" goes to annual view
   - Clicking "2025" goes to annual view for 2025
   - Current segment is not clickable (just text)

4. **AC4 (Period Navigation Arrows):** Given I am on monthly view for December 2025, When I use period navigation, Then:
   - Left arrow (◀) navigates to November 2025
   - Right arrow (▶) navigates to January 2026 (or disabled if future)
   - Keyboard shortcuts: Left/Right arrow keys
   - URL updates with new period

5. **AC5 (Quick Actions Menu):** Given I am on any dashboard view, When I access quick actions, Then I see shortcuts:
   - "Hoy" (Today) - jumps to daily view for current date
   - "Este Mes" (This Month) - jumps to monthly view for current month
   - "Este Año" (This Year) - jumps to annual view for current year
   - "Últimos 30 Días" (Last 30 Days) - placeholder for future

6. **AC6 (Year Selector Dropdown):** Given I am on annual or monthly view, When I click the year selector, Then:
   - Dropdown shows available years (company's data years)
   - Current year is highlighted
   - Selecting a year updates the view
   - Years with no data are shown but marked as "Sin datos"

7. **AC7 (Month Selector - Monthly View):** Given I am on monthly view, When I click the month selector, Then:
   - Dropdown or calendar picker shows 12 months
   - Current month is highlighted
   - Months with no data shown but marked differently
   - Selecting a month updates the view

8. **AC8 (Context Preservation):** Given I drill down from annual to December monthly, When I navigate back to annual and then to monthly again, Then:
   - Monthly view remembers December (or most recent selection)
   - Implemented via URL state or session storage

9. **AC9 (URL Deep Linking):** Given a URL like `/dashboard?view=monthly&year=2025&month=12`, When I open this URL directly, Then:
   - Dashboard loads the exact view specified
   - All navigation controls reflect the URL state
   - Share this URL and others see same view

10. **AC10 (Keyboard Navigation):** Given I am using the dashboard, When I use keyboard shortcuts, Then:
    - `←` / `→` arrows navigate to previous/next period
    - `Escape` returns to parent view (monthly → annual)
    - Tab navigation works correctly through all controls
    - Focus indicators are visible (accessibility)

## Tasks / Subtasks

- [x] Task 1: Create TimeNavigationTabs component (AC: #1, #2)
  - [x] 1.1: Create `frontend/src/components/dashboard/TimeNavigationTabs.tsx`
  - [x] 1.2: Implement tab buttons for Annual/Monthly/Daily
  - [x] 1.3: Active tab styling with visual indicator
  - [x] 1.4: Click handler updates URL and triggers view change
  - [x] 1.5: Daily tab as disabled placeholder (future)

- [x] Task 2: Enhance DashboardBreadcrumb component (AC: #3, #8)
  - [x] 2.1: Support 3-level depth: Dashboard > Year > Month
  - [x] 2.2: Make each segment clickable with navigation
  - [x] 2.3: Current (deepest) segment is plain text
  - [x] 2.4: Add location name when filtered (from Story 5-5)

- [x] Task 3: Implement PeriodNavigationArrows component (AC: #4)
  - [x] 3.1: Create previous/next arrow buttons
  - [x] 3.2: Calculate valid previous/next periods
  - [x] 3.3: Disable right arrow if period is in the future
  - [x] 3.4: Integrate with URL state management

- [x] Task 4: Create QuickActionsMenu component (AC: #5)
  - [x] 4.1: Create `frontend/src/components/dashboard/QuickActionsMenu.tsx`
  - [x] 4.2: Dropdown or popover with quick navigation options
  - [x] 4.3: "Hoy", "Este Mes", "Este Año" shortcuts
  - [x] 4.4: Calculate current date for navigation targets

- [x] Task 5: Implement YearSelector dropdown (AC: #6)
  - [x] 5.1: Create `frontend/src/components/dashboard/YearSelector.tsx`
  - [x] 5.2: Fetch available years from API or derive from data
  - [x] 5.3: Highlight current year
  - [x] 5.4: Mark years without data

- [x] Task 6: Implement MonthSelector component (AC: #7)
  - [x] 6.1: Create month dropdown or calendar picker
  - [x] 6.2: Spanish month names (Enero, Febrero, etc.)
  - [x] 6.3: Mark current month
  - [x] 6.4: Visual indicator for months with/without data

- [x] Task 7: URL state management enhancement (AC: #8, #9)
  - [x] 7.1: Ensure all navigation updates URL correctly
  - [x] 7.2: Parse URL on page load to restore state
  - [x] 7.3: Support deep linking with all parameters
  - [x] 7.4: Optional: Use sessionStorage for context preservation

- [x] Task 8: Keyboard navigation support (AC: #10)
  - [x] 8.1: Add keyboard event listeners for arrow keys
  - [x] 8.2: Implement Escape key for "go up" navigation
  - [x] 8.3: Ensure proper focus management
  - [x] 8.4: Add visible focus indicators (accessibility)

- [x] Task 9: Integrate into Dashboard.tsx (AC: #1, #2)
  - [x] 9.1: Add TimeNavigationTabs to dashboard layout
  - [x] 9.2: Wire up tab changes to view state
  - [x] 9.3: Ensure smooth transitions between views

- [x] Task 10: Unit tests (AC: #1, #3, #4, #5)
  - [x] 10.1: Test TimeNavigationTabs renders correctly
  - [x] 10.2: Test DashboardBreadcrumb generates correct links
  - [x] 10.3: Test PeriodNavigationArrows boundary conditions
  - [x] 10.4: Test QuickActionsMenu navigation targets

- [ ] Task 11: E2E navigation tests (DEFERRED)
  - [ ] 11.1: Test full drill-down flow: annual → monthly → daily
  - [ ] 11.2: Test breadcrumb navigation back
  - [ ] 11.3: Test deep link URL loading

## Dev Notes

### Navigation Component Layout

```
┌─────────────────────────────────────────────────────────────────┐
│  Dashboard > 2025 > Diciembre          [◀ Nov] [Ene ▶]  [⚡]    │
│  ─────────────────────────────────────────────────────────────  │
│  [ Anual ]  [ Mensual ]  [ Diario ]         ▼ 2025  ▼ Diciembre │
└─────────────────────────────────────────────────────────────────┘
     ↑            ↑            ↑               ↑         ↑
  Breadcrumb  Period Nav  Quick Actions   Year Sel  Month Sel
```

### URL State Pattern

```typescript
// Complete URL structure
/dashboard?view=monthly&year=2025&month=12&location_id=7

// Navigation handlers
const navigateToMonth = (year: number, month: number) => {
  const params = new URLSearchParams(searchParams);
  params.set('view', 'monthly');
  params.set('year', String(year));
  params.set('month', String(month));
  router.push(`/dashboard?${params.toString()}`);
};

const navigateToAnnual = (year: number) => {
  const params = new URLSearchParams(searchParams);
  params.set('view', 'annual');
  params.set('year', String(year));
  params.delete('month');
  router.push(`/dashboard?${params.toString()}`);
};
```

### Spanish Month Names Utility

```typescript
const SPANISH_MONTHS = [
  'Enero', 'Febrero', 'Marzo', 'Abril',
  'Mayo', 'Junio', 'Julio', 'Agosto',
  'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
];

const getSpanishMonthName = (month: number) => SPANISH_MONTHS[month - 1];
```

### Keyboard Shortcuts

```typescript
useEffect(() => {
  const handleKeyDown = (e: KeyboardEvent) => {
    if (e.key === 'ArrowLeft') navigateToPreviousPeriod();
    if (e.key === 'ArrowRight') navigateToNextPeriod();
    if (e.key === 'Escape') navigateUp();
  };

  window.addEventListener('keydown', handleKeyDown);
  return () => window.removeEventListener('keydown', handleKeyDown);
}, [currentPeriod]);
```

### Period Boundary Validation

```typescript
const canNavigateNext = (view: string, year: number, month?: number) => {
  const now = new Date();
  if (view === 'annual') return year < now.getFullYear();
  if (view === 'monthly') {
    const current = new Date(year, month! - 1);
    return current < now;
  }
  return false;
};
```

### Project Structure Notes

- **Components:** `src/components/dashboard/`
  - `TimeNavigationTabs.tsx` (new)
  - `PeriodNavigationArrows.tsx` (new)
  - `QuickActionsMenu.tsx` (new)
  - `YearSelector.tsx` (new or enhance existing)
  - `MonthSelector.tsx` (new)
  - `DashboardBreadcrumb.tsx` (enhance)

### Accessibility Requirements

- All interactive elements keyboard accessible
- Focus indicators visible (ring-2 ring-blue-500)
- ARIA labels on navigation buttons
- Screen reader announcements for view changes

### References

- [Source: docs/sprint-artifacts/stories/epic5/tech-spec-epic-5.md#Navigation-and-Views] - Hybrid time navigation design
- [Source: docs/sprint-artifacts/stories/epic5/tech-spec-epic-5.md#Workflows-and-Sequencing] - Dashboard load sequence
- [Source: docs/sprint-artifacts/stories/epic5/5-2-annual-dashboard-frontend-ui.md#Task-6] - Initial breadcrumb
- [Source: docs/ux-design-specification.md] - 2-5 minute analysis window goal

## Dev Agent Record

### Context Reference

- docs/sprint-artifacts/stories/epic5/5-6-hybrid-time-granularity-navigation.context.xml

### Agent Model Used

Claude Opus 4.5 (claude-opus-4-5-20251101)

### Debug Log References

N/A - No significant debug issues encountered

### Completion Notes List

1. **All 10 main tasks completed** - Full implementation of hybrid time navigation system
2. **Task 11 (E2E tests) intentionally deferred** per story specification
3. **TypeScript compilation clean** - No type errors
4. **Unit tests pass** - All 99 navigation-related tests pass
5. **Component architecture**: Created centralized `useDashboardNavigation` hook for URL state management and keyboard navigation to avoid code duplication across components
6. **Breadcrumb enhancement**: Added support for daily view, location filter indicator with pin icon, clickable year segment in monthly view, and aria-current accessibility attribute
7. **Spanish localization**: All UI labels in Spanish (month names, quick action labels, selectors)
8. **Accessibility**: ARIA attributes on all interactive elements, focus rings, keyboard navigation (arrow keys, Escape)
9. **Future-proof design**: Daily view tab and "Últimos 30 Días" quick action are disabled placeholders for future implementation
10. **Pre-existing test failures**: 49 tests in other components were already failing before this story - not related to navigation changes

### File List

**NEW FILES:**
- `frontend/src/components/dashboard/TimeNavigationTabs.tsx` - Tab buttons for Annual/Monthly/Daily view switching
- `frontend/src/components/dashboard/PeriodNavigationArrows.tsx` - Previous/Next period navigation with Spanish month abbreviations
- `frontend/src/components/dashboard/QuickActionsMenu.tsx` - Dropdown menu with Hoy, Este Mes, Este Año shortcuts
- `frontend/src/components/dashboard/YearSelector.tsx` - Year dropdown with "Sin datos" markers
- `frontend/src/components/dashboard/MonthSelector.tsx` - Month dropdown with Spanish names and future-disabling
- `frontend/src/components/dashboard/DashboardNavigationBar.tsx` - Container combining all navigation components
- `frontend/src/hooks/useDashboardNavigation.ts` - Centralized navigation hook for URL state and keyboard shortcuts
- `frontend/src/components/dashboard/__tests__/TimeNavigationTabs.test.tsx` - Unit tests (18 tests)
- `frontend/src/components/dashboard/__tests__/PeriodNavigationArrows.test.tsx` - Unit tests (20 tests)
- `frontend/src/components/dashboard/__tests__/QuickActionsMenu.test.tsx` - Unit tests (18 tests)
- `frontend/src/components/dashboard/__tests__/YearSelector.test.tsx` - Unit tests (13 tests)
- `frontend/src/components/dashboard/__tests__/MonthSelector.test.tsx` - Unit tests (17 tests)

**MODIFIED FILES:**
- `frontend/src/components/dashboard/DashboardBreadcrumb.tsx` - Enhanced with daily view support, location filter indicator, clickable segments
- `frontend/src/pages/Dashboard.tsx` - Integrated useDashboardNavigation hook and DashboardNavigationBar component
- `frontend/src/components/dashboard/__tests__/DashboardBreadcrumb.test.tsx` - Added Story 5.6 tests (13 tests)

---

## Change Log

| Date | Author | Change |
|------|--------|--------|
| 2025-12-07 | SM Agent (Claude Opus 4.5) | Story drafted from create-story workflow |
| 2025-12-08 | Code Review Agent | Code review completed - APPROVED |

---

## Code Review Notes

**Review Date:** 2025-12-08
**Reviewer:** Code Review Agent (Claude Opus 4.5)
**Status:** ✅ **APPROVED**

### Acceptance Criteria Validation

| AC | Description | Status |
|---|---|---|
| AC#1 | TimeNavigationTabs displays tabs with visual indicator | ✅ PASS |
| AC#2 | Tabs trigger URL state change | ✅ PASS |
| AC#3 | Breadcrumb segments navigate to appropriate views | ✅ PASS |
| AC#4 | Period arrows navigate prev/next with future disabled | ✅ PASS |
| AC#5 | Quick Actions menu with shortcuts | ✅ PASS |
| AC#6 | Year selector with "Sin datos" marking | ✅ PASS |
| AC#7 | Month selector with Spanish names | ✅ PASS |
| AC#8 | Context preservation on drill-up | ✅ PASS |
| AC#9 | URL state reflects selection | ✅ PASS |
| AC#10 | Keyboard navigation (Arrow keys, Escape) | ✅ PASS |

### Task Completion Summary

- **Tasks 1-10:** All completed and verified
- **Task 11 (E2E tests):** Deferred to story 5-13 per implementation notes

### Test Results

```
Test Files  6 passed (6)
      Tests  99 passed (99)
   Duration  2.54s
```

### Code Quality Assessment

**Strengths:**
- Clean component architecture with single responsibility
- Comprehensive accessibility support (ARIA labels, roles, keyboard navigation)
- Consistent Spanish UI strings for Chilean market
- Strong TypeScript typing with no compile errors
- Well-documented components with JSDoc comments referencing story/task

**Tech Spec Alignment:**
- Implementation matches Epic 5 tech-spec component definitions
- URL state management follows prescribed pattern
- Spanish month names align with Chilean locale requirements

### Recommendation

This story demonstrates high-quality implementation with comprehensive test coverage. All acceptance criteria are satisfied. The deferred E2E tests are noted and planned for story 5-13.

**No blocking issues identified.**
