# Shared Components Inventory

This document catalogs all shared React components in the MasMeCrece frontend.
Use this inventory to find existing components before creating new ones.

**Last Updated:** 2025-12-11
**Source:** Epic 5 Retrospective Action Item #3

---

## How to Use This Inventory

1. **Before creating a new component:** Search this document for similar functionality
2. **After creating a shared component:** Add it to this inventory
3. **During code review:** Verify new components are documented here

### Quick Search Commands

```bash
# Find components by name
grep -r "LocationBreakdown" frontend/src/components/

# Find components by functionality
grep -r "location" frontend/src/components/ --include="*.tsx" | grep -i "function\|const.*="

# Find all component files
find frontend/src/components -name "*.tsx" | head -20

# Find imports of a component
grep -r "import.*LocationBreakdownPanel" frontend/src/
```

### When to Reuse vs Create New

```
Do you need a component that displays X?
│
├─ YES: Search for existing components
│   │
│   ├─ Found similar component?
│   │   │
│   │   ├─ YES: Can you extend it?
│   │   │   │
│   │   │   ├─ YES: Extend existing component
│   │   │   │   - Add new props if needed
│   │   │   │   - Update existing consumers if API changes
│   │   │   │
│   │   │   └─ NO: Document why in story, create new
│   │   │
│   │   └─ NO: Create new shared component
│   │       - Document in inventory
│   │       - Check for existing implementations to replace
│   │
│   └─ Not found: Create new shared component
│       - Document in inventory
│
└─ NO: No component needed
```

---

## Dashboard Components

### LocationBreakdownPanel
- **Purpose:** Display multi-location comparison with horizontal bar chart and cards
- **Location:** `src/components/dashboard/LocationBreakdownPanel.tsx`
- **Props:**
  - `locations: LocationMetrics[]` - Array of location data
  - `selectedLocationId?: number` - Currently selected location
  - `onLocationSelect?: (id: number) => void` - Click handler
  - `showChart?: boolean` - Whether to show bar chart
- **Consumers:**
  - `src/components/dashboard/AnnualDashboard.tsx`
  - `src/components/dashboard/MonthlyDashboard.tsx`
  - `src/pages/Dashboard.tsx`

### LocationCard
- **Purpose:** Individual location card with rank badge and revenue percentage
- **Location:** `src/components/dashboard/LocationCard.tsx`
- **Props:**
  - `location: LocationMetrics` - Location data
  - `rank: number` - Ranking (1, 2, 3, etc.)
  - `revenuePct: number` - Percentage of total revenue
  - `isSelected?: boolean` - Selected state
  - `onClick?: () => void` - Click handler
- **Consumers:**
  - `src/components/dashboard/LocationBreakdownPanel.tsx`

### LocationComparisonChart
- **Purpose:** Horizontal bar chart comparing location revenues
- **Location:** `src/components/dashboard/LocationComparisonChart.tsx`
- **Library:** Recharts
- **Props:**
  - `locations: LocationMetrics[]` - Location data
  - `onLocationClick?: (id: number) => void` - Bar click handler
- **Consumers:**
  - `src/components/dashboard/LocationBreakdownPanel.tsx`

### MonthlyCard
- **Purpose:** Card showing monthly summary with hover prefetch and click-to-drill
- **Location:** `src/components/dashboard/MonthlyCard.tsx`
- **Props:**
  - `month: MonthlyCardData` - Monthly data
  - `onClick?: () => void` - Click handler
  - `onHover?: () => void` - Hover handler for prefetch
- **Consumers:**
  - `src/components/dashboard/AnnualDashboard.tsx`

### DashboardSummaryCard
- **Purpose:** Summary metric card with label, value, and optional trend
- **Location:** `src/components/dashboard/DashboardSummaryCard.tsx`
- **Props:**
  - `label: string` - Metric label
  - `value: string` - Formatted value
  - `trend?: number` - Percentage change
- **Consumers:**
  - `src/components/dashboard/AnnualDashboard.tsx`
  - `src/components/dashboard/MonthlyDashboard.tsx`

### AnnualDashboard
- **Purpose:** Main annual view showing year summary with monthly breakdown
- **Location:** `src/components/dashboard/AnnualDashboard.tsx`
- **Props:**
  - `year: number` - Year to display
  - `companyId: number` - Company ID
  - `locationId?: number` - Optional location filter
- **Consumers:**
  - `src/pages/Dashboard.tsx`

### MonthlyDashboard
- **Purpose:** Monthly drill-down view with daily chart and product table
- **Location:** `src/components/dashboard/MonthlyDashboard.tsx`
- **Props:**
  - `year: number` - Year
  - `month: number` - Month (1-12)
  - `companyId: number` - Company ID
  - `locationId?: number` - Optional location filter
- **Consumers:**
  - `src/pages/Dashboard.tsx`

---

## Navigation Components

### TimeNavigationTabs
- **Purpose:** Tabs for switching between Annual and Monthly views
- **Location:** `src/components/dashboard/TimeNavigationTabs.tsx`
- **Props:**
  - `activeView: 'annual' | 'monthly'`
  - `onChange: (view) => void`
- **Consumers:**
  - `src/components/dashboard/DashboardNavigationBar.tsx`

### YearSelector
- **Purpose:** Dropdown for selecting year
- **Location:** `src/components/dashboard/YearSelector.tsx`
- **Props:**
  - `selectedYear: number`
  - `availableYears: number[]`
  - `onChange: (year) => void`
- **Consumers:**
  - `src/components/dashboard/DashboardNavigationBar.tsx`

### MonthSelector
- **Purpose:** Dropdown for selecting month
- **Location:** `src/components/dashboard/MonthSelector.tsx`
- **Props:**
  - `selectedMonth: number`
  - `onChange: (month) => void`
- **Consumers:**
  - `src/components/dashboard/DashboardNavigationBar.tsx`

### PeriodNavigationArrows
- **Purpose:** Arrow buttons for prev/next period navigation
- **Location:** `src/components/dashboard/PeriodNavigationArrows.tsx`
- **Props:**
  - `onPrev: () => void`
  - `onNext: () => void`
  - `hasPrev: boolean`
  - `hasNext: boolean`
- **Consumers:**
  - `src/components/dashboard/DashboardNavigationBar.tsx`

### DashboardNavigationBar
- **Purpose:** Combined navigation bar with tabs, selectors, and arrows
- **Location:** `src/components/dashboard/DashboardNavigationBar.tsx`
- **Consumers:**
  - `src/pages/Dashboard.tsx`

### DashboardBreadcrumb
- **Purpose:** Breadcrumb showing current navigation path
- **Location:** `src/components/dashboard/DashboardBreadcrumb.tsx`
- **Props:**
  - `year: number`
  - `month?: number`
  - `locationName?: string`
- **Consumers:**
  - `src/pages/Dashboard.tsx`

### QuickActionsMenu
- **Purpose:** Quick actions dropdown (export, settings, etc.)
- **Location:** `src/components/dashboard/QuickActionsMenu.tsx`
- **Consumers:**
  - `src/components/dashboard/DashboardNavigationBar.tsx`

### CompanySwitcher
- **Purpose:** Dropdown for switching between companies
- **Location:** `src/components/navigation/CompanySwitcher.tsx`
- **Props:**
  - `currentCompanyId: number`
  - `onSwitch: (companyId) => void`
- **Consumers:**
  - `src/layouts/MainLayout.tsx`
  - `src/pages/Dashboard.tsx`

---

## Empty/Error State Components

### EmptyStateWelcome
- **Purpose:** Welcome screen for users with no data
- **Location:** `src/components/dashboard/EmptyStateWelcome.tsx`
- **Props:**
  - `userName?: string`
  - `onUploadClick?: () => void`
- **Consumers:**
  - `src/pages/Dashboard.tsx`

### EmptyPeriod
- **Purpose:** Empty state for periods without data
- **Location:** `src/components/dashboard/EmptyPeriod.tsx`
- **Props:**
  - `periodType: 'year' | 'month'`
  - `period: string`
- **Consumers:**
  - `src/components/dashboard/AnnualDashboard.tsx`
  - `src/components/dashboard/MonthlyDashboard.tsx`

### ErrorDisplay
- **Purpose:** Error state with retry button
- **Location:** `src/components/dashboard/ErrorDisplay.tsx`
- **Props:**
  - `error: Error`
  - `onRetry?: () => void`
- **Consumers:**
  - `src/pages/Dashboard.tsx`

### DashboardSkeleton
- **Purpose:** Loading skeleton matching dashboard layout
- **Location:** `src/components/dashboard/DashboardSkeleton.tsx`
- **Props:**
  - `view?: 'annual' | 'monthly'`
- **Consumers:**
  - `src/pages/Dashboard.tsx`

### ErrorBoundary
- **Purpose:** React Error Boundary wrapper
- **Location:** `src/components/ErrorBoundary.tsx`
- **Props:**
  - `fallback?: ReactNode`
  - `children: ReactNode`
- **Consumers:**
  - `src/App.tsx`
  - `src/pages/Dashboard.tsx`

---

## Chart Components

### DailyRevenueChart
- **Purpose:** Line chart showing daily revenue over a month
- **Location:** `src/components/dashboard/DailyRevenueChart.tsx`
- **Library:** Recharts
- **Props:**
  - `data: DailyData[]`
  - `onPointClick?: (day) => void`
- **Consumers:**
  - `src/components/dashboard/MonthlyDashboard.tsx`

### TopProductsTable
- **Purpose:** Table showing top products by revenue
- **Location:** `src/components/dashboard/TopProductsTable.tsx`
- **Props:**
  - `products: ProductData[]`
  - `maxRows?: number`
- **Consumers:**
  - `src/components/dashboard/MonthlyDashboard.tsx`

---

## Status Indicators

### OfflineIndicator
- **Purpose:** Banner showing offline status
- **Location:** `src/components/dashboard/OfflineIndicator.tsx`
- **Consumers:**
  - `src/pages/Dashboard.tsx`

### StaleDataIndicator
- **Purpose:** Warning when data is older than threshold
- **Location:** `src/components/dashboard/StaleDataIndicator.tsx`
- **Props:**
  - `lastUpdated: Date`
  - `thresholdMinutes?: number`
- **Consumers:**
  - `src/pages/Dashboard.tsx`

### DemoBanner (Dashboard)
- **Purpose:** Banner indicating demo mode in dashboard
- **Location:** `src/components/dashboard/DemoBanner.tsx`
- **Consumers:**
  - `src/pages/Dashboard.tsx`

### DemoBanner (Demo Module)
- **Purpose:** Banner indicating demo mode globally
- **Location:** `src/components/demo/DemoBanner.tsx`
- **Consumers:**
  - `src/layouts/MainLayout.tsx`

### DemoIndicator
- **Purpose:** Small indicator for demo mode status
- **Location:** `src/components/demo/DemoIndicator.tsx`
- **Consumers:**
  - `src/layouts/MainLayout.tsx`

---

## Upload Components

### CSVUploadZone
- **Purpose:** Drag-and-drop zone for CSV file upload
- **Location:** `src/components/upload/CSVUploadZone.tsx`
- **Props:**
  - `onFileSelect: (file: File) => void`
  - `accept?: string`
  - `maxSize?: number`
- **Consumers:**
  - `src/pages/Upload.tsx`

### ColumnMapper
- **Purpose:** Interface for mapping CSV columns to expected fields
- **Location:** `src/components/upload/ColumnMapper.tsx`
- **Props:**
  - `columns: string[]`
  - `mapping: Record<string, string>`
  - `onChange: (mapping) => void`
- **Consumers:**
  - `src/pages/Upload.tsx`

### ValidationStatus
- **Purpose:** Display validation progress and results
- **Location:** `src/components/upload/ValidationStatus.tsx`
- **Props:**
  - `status: ValidationStatus`
  - `errors?: ValidationError[]`
- **Consumers:**
  - `src/pages/Upload.tsx`

### ValidationErrorReport
- **Purpose:** Paginated table of validation errors with sorting/filtering
- **Location:** `src/components/upload/ValidationErrorReport.tsx`
- **Props:**
  - `errors: ValidationError[]`
  - `onDownload?: () => void`
- **Consumers:**
  - `src/pages/Upload.tsx`

### ProcessingStatus
- **Purpose:** Display upload processing progress
- **Location:** `src/components/upload/ProcessingStatus.tsx`
- **Props:**
  - `uploadId: number`
  - `status: UploadStatus`
- **Consumers:**
  - `src/pages/Upload.tsx`
  - `src/pages/UploadHistory.tsx`

### FormatOverride
- **Purpose:** Allow user to override detected formats
- **Location:** `src/components/upload/FormatOverride.tsx`
- **Props:**
  - `detectedFormat: string`
  - `onOverride: (format) => void`
- **Consumers:**
  - `src/pages/Upload.tsx`

### MixedFormatWarning
- **Purpose:** Warning when mixed formats detected
- **Location:** `src/components/upload/MixedFormatWarning.tsx`
- **Props:**
  - `conflicts: FormatConflict[]`
- **Consumers:**
  - `src/pages/Upload.tsx`

### POSBadge
- **Purpose:** Display detected POS system with branding
- **Location:** `src/components/upload/POSBadge.tsx`
- **Props:**
  - `posSystem: string`
  - `confidence: number`
  - `variant?: 'full' | 'compact' | 'inline'`
  - `size?: 'sm' | 'md' | 'lg'`
- **Consumers:**
  - `src/components/upload/ProcessingStatus.tsx`
  - `src/components/upload/UploadDetailModal.tsx`
  - `src/pages/UploadHistory.tsx`

### UploadHistoryFilters
- **Purpose:** Collapsible filter panel for upload history
- **Location:** `src/components/upload/UploadHistoryFilters.tsx`
- **Consumers:**
  - `src/pages/UploadHistory.tsx`

### UploadDetailModal
- **Purpose:** Modal showing upload details and data lineage
- **Location:** `src/components/upload/UploadDetailModal.tsx`
- **Props:**
  - `uploadId: number`
  - `onClose: () => void`
- **Consumers:**
  - `src/pages/UploadHistory.tsx`

### MappingTemplateSelector
- **Purpose:** Dropdown to select saved mapping templates
- **Location:** `src/components/upload/MappingTemplateSelector.tsx`
- **Props:**
  - `onSelect: (template) => void`
- **Consumers:**
  - `src/pages/Upload.tsx`

### SaveMappingDialog
- **Purpose:** Dialog to save current mapping as template
- **Location:** `src/components/upload/SaveMappingDialog.tsx`
- **Props:**
  - `mapping: Record<string, string>`
  - `onSave: (name) => void`
- **Consumers:**
  - `src/pages/Upload.tsx`

### MappingTemplatesManager
- **Purpose:** Full management interface for mapping templates
- **Location:** `src/components/upload/MappingTemplatesManager.tsx`
- **Consumers:**
  - `src/pages/Settings.tsx`

### UploadModeSelector
- **Purpose:** Toggle between append and replace modes
- **Location:** `src/components/upload/UploadModeSelector.tsx`
- **Props:**
  - `mode: 'append' | 'replace'`
  - `onChange: (mode) => void`
- **Consumers:**
  - `src/pages/Upload.tsx`

### FormatDetectionDisplay
- **Purpose:** Display auto-detected format information
- **Location:** `src/components/upload/FormatDetectionDisplay.tsx`
- **Consumers:**
  - `src/pages/Upload.tsx`

### UploadPreview
- **Purpose:** Preview of parsed CSV data before import
- **Location:** `src/components/upload/UploadPreview.tsx`
- **Props:**
  - `data: ParsedData`
  - `rowLimit?: number`
- **Consumers:**
  - `src/pages/Upload.tsx`

---

## Auth Components

### AuthLayout
- **Purpose:** Layout wrapper for auth pages (login, register, etc.)
- **Location:** `src/components/auth/AuthLayout.tsx`
- **Consumers:**
  - `src/pages/Login.tsx`
  - `src/pages/Register.tsx`
  - `src/pages/ForgotPassword.tsx`

### FormInput
- **Purpose:** Styled form input with label and error handling
- **Location:** `src/components/auth/FormInput.tsx`
- **Props:**
  - `label: string`
  - `error?: string`
  - `...inputProps`
- **Consumers:**
  - `src/pages/Login.tsx`
  - `src/pages/Register.tsx`

### PasswordInput
- **Purpose:** Password input with show/hide toggle
- **Location:** `src/components/auth/PasswordInput.tsx`
- **Props:**
  - `label?: string`
  - `error?: string`
  - `...inputProps`
- **Consumers:**
  - `src/pages/Login.tsx`
  - `src/pages/Register.tsx`

### GoogleOAuthButton
- **Purpose:** Google OAuth sign-in button
- **Location:** `src/components/auth/GoogleOAuthButton.tsx`
- **Consumers:**
  - `src/pages/Login.tsx`
  - `src/pages/Register.tsx`

---

## Common/Utility Components

### Button
- **Purpose:** Styled button with variants and loading state
- **Location:** `src/components/common/Button.tsx`
- **Props:**
  - `variant?: 'primary' | 'secondary' | 'danger'`
  - `loading?: boolean`
  - `disabled?: boolean`
- **Consumers:**
  - Multiple pages and components

### Spinner
- **Purpose:** Loading spinner
- **Location:** `src/components/common/Spinner.tsx`
- **Props:**
  - `size?: 'sm' | 'md' | 'lg'`
- **Consumers:**
  - Multiple pages and components

---

## Company & Location Components

### CompanySettingsForm
- **Purpose:** Form for editing company settings
- **Location:** `src/components/company/CompanySettingsForm.tsx`
- **Consumers:**
  - `src/pages/Settings.tsx`

### DataPrivacy
- **Purpose:** Data privacy and export/deletion interface
- **Location:** `src/components/company/DataPrivacy.tsx`
- **Consumers:**
  - `src/pages/Settings.tsx`

### DataProcessingTimeline
- **Purpose:** Visual timeline of data processing steps
- **Location:** `src/components/company/DataProcessingTimeline.tsx`
- **Consumers:**
  - `src/components/company/DataPrivacy.tsx`

### DeleteCompanyModal
- **Purpose:** Multi-step confirmation for company deletion
- **Location:** `src/components/company/DeleteCompanyModal.tsx`
- **Props:**
  - `companyId: number`
  - `companyName: string`
  - `onConfirm: () => void`
  - `onClose: () => void`
- **Consumers:**
  - `src/pages/Settings.tsx`

### LocationsList
- **Purpose:** List of company locations with actions
- **Location:** `src/components/locations/LocationsList.tsx`
- **Consumers:**
  - `src/pages/Settings.tsx`

### LocationFormModal
- **Purpose:** Modal form for creating/editing locations
- **Location:** `src/components/locations/LocationFormModal.tsx`
- **Props:**
  - `location?: Location`
  - `onSave: (data) => void`
  - `onClose: () => void`
- **Consumers:**
  - `src/pages/Settings.tsx`

### DeleteLocationModal
- **Purpose:** Confirmation modal for location deletion
- **Location:** `src/components/locations/DeleteLocationModal.tsx`
- **Consumers:**
  - `src/pages/Settings.tsx`

### RUTInput
- **Purpose:** Input for Chilean RUT with auto-formatting
- **Location:** `src/components/companies/RUTInput.tsx`
- **Props:**
  - `value: string`
  - `onChange: (rut) => void`
  - `error?: string`
- **Consumers:**
  - `src/pages/CompanyCreate.tsx`
  - `src/components/company/CompanySettingsForm.tsx`

---

## Demo Mode Components

### IndustrySelectionModal
- **Purpose:** Modal for selecting demo industry
- **Location:** `src/components/demo/IndustrySelectionModal.tsx`
- **Consumers:**
  - `src/pages/Dashboard.tsx` (first visit)

---

## Data Management Components

### DeleteDataModal
- **Purpose:** 4-step modal for period data deletion with confirmation
- **Location:** `src/components/data/DeleteDataModal.tsx`
- **Props:**
  - `companyId: number`
  - `onConfirm: (period, type) => void`
  - `onClose: () => void`
- **Consumers:**
  - `src/pages/Settings.tsx`
  - `src/pages/UploadHistory.tsx`

---

## Adding New Components

When adding a new shared component:

1. Create the component in appropriate directory under `src/components/`
2. Add tests in `__tests__/` subdirectory
3. **Add entry to this inventory** with:
   - Purpose
   - Location
   - Props
   - Consumers (files that import it)
4. Update existing consumers if the component replaces inline implementations
5. Update code review PR description to reference this inventory

---

## Changelog

| Date | Author | Change |
|------|--------|--------|
| 2025-12-11 | Dev Agent (Claude Opus 4.5) | Initial inventory created from Story 6-0.3 |
