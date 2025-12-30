# Story 7.5: Sector Consolidation Strategy (3 Initial Sectors)

Status: drafted

## Story

As a **user creating a company**,
I want **to select my business sector from a simple 3-option list**,
so that **I can be grouped with similar businesses for meaningful benchmarking comparisons**.

## Background

This story implements the initial sector model with 3 consolidated sectors (Retail, Food Service, Other) to achieve faster critical mass for k-anonymity thresholds. A simpler sector model means each sector reaches the k=5 threshold faster, enabling real benchmarking sooner.

**Key dependencies:**
- Epic 3 company creation flow exists
- Story 7-1 (K-Anonymity Aggregation) uses sector for grouping

**PRD Requirements Implemented:**
- FR6.30-6.48: Sector consolidation for faster critical mass

**Note:** This story should ideally be implemented BEFORE Story 7-1 as it establishes the sector column that the aggregation engine groups by.

## Acceptance Criteria

1. **AC1 (Three Sectors Available):** Given the sector selection UI, When displaying options, Then exactly 3 sectors are available:
   - "Retail" (retail) - Stores, e-commerce, product sales
   - "Food Service" (food_service) - Restaurants, cafes, catering
   - "Other" (other) - All other business types

2. **AC2 (Sector Dropdown):** Given a user is creating a company, When they reach the company details step, Then:
   - Sector dropdown is displayed after industry field
   - Default selection is "Other"
   - Selection is required (cannot proceed without choosing)

3. **AC3 (Database Storage):** Given a user completes company creation with sector selection, When the company is saved, Then:
   - `companies.sector` column stores the selected value
   - Value is one of: 'retail', 'food_service', 'other'
   - Can be verified via GET /companies/{id} response

4. **AC4 (Aggregation Grouping):** Given sector_aggregation_task runs, When calculating sector averages, Then:
   - GROUP BY includes companies.sector
   - Each sector's averages calculated separately
   - K-anonymity checked per sector

5. **AC5 (Settings Display):** Given a company exists with a sector, When viewing company settings, Then:
   - Current sector is displayed
   - Sector can be changed by owner/manager
   - Change reflected in next aggregation cycle

## Tasks / Subtasks

- [ ] Task 1: Database migration (AC: #3)
  - [ ] 1.1: Add `sector VARCHAR(50) DEFAULT 'other'` to companies table
  - [ ] 1.2: Create migration with default value for existing companies
  - [ ] 1.3: Add CHECK constraint for valid sector values

- [ ] Task 2: Backend schema updates (AC: #3)
  - [ ] 2.1: Add sector field to CompanyCreate schema
  - [ ] 2.2: Add sector field to CompanyResponse schema
  - [ ] 2.3: Add sector field to CompanyUpdate schema
  - [ ] 2.4: Create SectorEnum with 3 values

- [ ] Task 3: Sector dropdown component (AC: #2)
  - [ ] 3.1: Create SectorDropdown.tsx component
  - [ ] 3.2: Add 3 sector options with Spanish labels
  - [ ] 3.3: Add descriptions for each sector
  - [ ] 3.4: Style with existing form component patterns

- [ ] Task 4: Company creation integration (AC: #2)
  - [ ] 4.1: Add SectorDropdown to company creation form
  - [ ] 4.2: Position after industry/category field
  - [ ] 4.3: Set "Other" as default
  - [ ] 4.4: Make field required

- [ ] Task 5: Settings page integration (AC: #5)
  - [ ] 5.1: Display current sector in company settings
  - [ ] 5.2: Add sector change capability (owner/manager only)
  - [ ] 5.3: Show confirmation before sector change

- [ ] Task 6: Update sector_aggregation_task (AC: #4)
  - [ ] 6.1: Ensure GROUP BY includes sector column
  - [ ] 6.2: Verify k-anonymity check per sector
  - [ ] 6.3: Update Redis cache keys to include sector

- [ ] Task 7: Unit tests - Backend (AC: #3, #4)
  - [ ] 7.1: Test company creation with sector
  - [ ] 7.2: Test sector validation (only 3 valid values)
  - [ ] 7.3: Test sector in GET /companies response
  - [ ] 7.4: Test aggregation groups by sector

- [ ] Task 8: Unit tests - Frontend (AC: #1, #2)
  - [ ] 8.1: Test SectorDropdown renders 3 options
  - [ ] 8.2: Test default selection is "Other"
  - [ ] 8.3: Test sector included in form submission
  - [ ] 8.4: Test settings page displays sector

## Dev Notes

### Implementation Approach

**Sector Enum:**
```python
from enum import Enum

class Sector(str, Enum):
    RETAIL = "retail"
    FOOD_SERVICE = "food_service"
    OTHER = "other"

    @classmethod
    def get_display_name(cls, sector: str) -> str:
        display_names = {
            "retail": "Retail",
            "food_service": "Food Service",
            "other": "Other"
        }
        return display_names.get(sector, sector)
```

**Spanish Labels:**
```typescript
const SECTOR_OPTIONS = [
  { value: 'retail', label: 'Retail', description: 'Tiendas, e-commerce, venta de productos' },
  { value: 'food_service', label: 'Food Service', description: 'Restaurantes, cafés, catering' },
  { value: 'other', label: 'Otro', description: 'Otros tipos de negocio' }
];
```

**Migration:**
```python
def upgrade():
    op.add_column('companies', sa.Column('sector', sa.String(50),
                                          nullable=False, server_default='other'))
    op.create_check_constraint(
        'ck_companies_sector_valid',
        'companies',
        "sector IN ('retail', 'food_service', 'other')"
    )
```

### Project Structure Notes

**Files to create:**
- `frontend/src/components/company/SectorDropdown.tsx`

**Files to modify:**
- `backend/app/models/company.py` - Add sector column
- `backend/app/schemas/company.py` - Add sector field
- `frontend/src/components/company/CompanyCreationForm.tsx` - Add dropdown
- `backend/app/services/sector_aggregation.py` - Ensure sector grouping

### Team Standards Compliance

- **Testing priority:** HIGH (foundational for benchmarking)
- **Definition of Done:** Migration tested, existing companies get 'other' default
- **Code Review checklist:** Enum migration pattern followed

### Why 3 Sectors?

The PRD specifies starting with 3 broad sectors to:
1. **Faster Critical Mass:** Each sector reaches k=5 companies faster
2. **Simpler UX:** Users don't struggle with 20+ granular options
3. **Future Expansion:** Can add more sectors when user base grows

### References

- [Source: docs/sprint-artifacts/tech-spec-epic-7.md#Story-7-5] - Acceptance criteria AC26-AC30
- [Source: docs/team-standards.md#Enum-Migrations] - Enum migration patterns
- [Source: docs/architecture.md] - Data model conventions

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
