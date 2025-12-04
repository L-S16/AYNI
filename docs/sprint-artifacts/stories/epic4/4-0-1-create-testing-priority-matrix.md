# Story 4.0.1: Create Testing Priority Matrix

Status: done

## Story

As a **Developer or Scrum Master**,
I want **a Testing Priority Matrix document that categorizes tests by criticality (CRITICAL, HIGH, MEDIUM, LOW)**,
so that **I can prioritize testing efforts on what matters most and avoid blocking feature delivery with low-priority test failures**.

## Acceptance Criteria

1. **AC1:** A new document exists at `docs/devops/testing/TESTING_PRIORITY_MATRIX.md`
2. **AC2:** The document defines 4 priority levels with clear definitions:
   - **CRITICAL:** Security, data integrity, financial accuracy (100% coverage target)
   - **HIGH:** Core user workflows (80% coverage target)
   - **MEDIUM:** Edge cases, error handling (60% coverage target)
   - **LOW:** Polish, UI details (manual or skip)
3. **AC3:** The document includes examples for each priority level using masmecrece-specific features
4. **AC4:** The document includes Epic 4 testing priorities as a concrete application:
   - CRITICAL: Aggregation calculations (Story 4-6), RLS on transactions table
   - HIGH: CSV parsing, column mapping validation
   - MEDIUM: Format auto-detection, error messages
   - LOW: Drag-drop animations, badge styling
5. **AC5:** The document provides guidance on when to defer vs. fix failing tests
6. **AC6:** The testing-strategy.md document is updated to reference the new priority matrix

## Tasks / Subtasks

- [x] Task 1: Create `docs/devops/testing/TESTING_PRIORITY_MATRIX.md` (AC: #1)
  - [x] 1.1: Create file with document header and overview section
  - [x] 1.2: Add priority level definitions table (CRITICAL/HIGH/MEDIUM/LOW)
  - [x] 1.3: Add coverage target guidance for each level

- [x] Task 2: Add masmecrece-specific examples for each priority level (AC: #2, #3)
  - [x] 2.1: CRITICAL examples: RLS tenant isolation, aggregation math, JWT authentication
  - [x] 2.2: HIGH examples: CSV upload→parse→save flow, company creation, login flow
  - [x] 2.3: MEDIUM examples: Invalid file format handling, network errors, validation messages
  - [x] 2.4: LOW examples: Loading spinners, button hover states, badge animations

- [x] Task 3: Add Epic 4 testing priorities section (AC: #4)
  - [x] 3.1: Document Epic 4 CRITICAL tests (aggregation pipeline, RLS on transactions)
  - [x] 3.2: Document Epic 4 HIGH tests (CSV parsing, column mapping)
  - [x] 3.3: Document Epic 4 MEDIUM tests (format detection, error messages)
  - [x] 3.4: Document Epic 4 LOW tests (UI polish, animations)

- [x] Task 4: Add test deferral guidance (AC: #5)
  - [x] 4.1: Document when to defer tests (LOW priority, blocking feature, post-MVP)
  - [x] 4.2: Document when to fix immediately (CRITICAL, HIGH with security/data impact)
  - [x] 4.3: Add decision flowchart or checklist

- [x] Task 5: Update testing-strategy.md to reference priority matrix (AC: #6)
  - [x] 5.1: Add reference to TESTING_PRIORITY_MATRIX.md in philosophy section
  - [x] 5.2: Ensure coverage targets align between documents

- [x] Task 6: Validation and verification
  - [x] 6.1: Verify document follows existing docs/devops/testing/ format
  - [x] 6.2: Review against Epic 3 retrospective action item requirements
  - [x] 6.3: Confirm all acceptance criteria met

## Dev Notes

### Source and Rationale

This story directly addresses **Epic 3 Retrospective Action Item #1**: "Create Testing Prioritization Matrix Document" with HIGH priority. The user (Gabe) explicitly requested:

> "We spent too much time trying to fix our testing base. Something that may have helped was some kind of document that tells us 'this testing is critical', 'this is high', 'this is medium', 'this is low' so we can prioritize and proceed with feature creation."

[Source: docs/sprint-artifacts/retrospectives/epic-3-retro-2025-11-25.md#Action-Items]

### Architecture and Patterns

- **Document Location:** `docs/devops/testing/` follows existing documentation structure
- **Naming Convention:** Use `TESTING_PRIORITY_MATRIX.md` (uppercase for emphasis, consistent with `TESTING_STRATEGY.md`)
- **Integration:** Reference from testing-strategy.md to maintain single source of truth

[Source: docs/architecture/testing-strategy.md]

### Testing Priorities from Retrospective

The Epic 3 retrospective already proposed a Testing Prioritization Matrix:

| Priority | Definition | Example | Coverage Target |
|----------|------------|---------|-----------------|
| **CRITICAL** | Security, data integrity, financial accuracy | RLS isolation, aggregation math | 100% |
| **HIGH** | Core user workflows | CSV upload → parse → save flow | 80% |
| **MEDIUM** | Edge cases, error handling | Invalid file formats, network errors | 60% |
| **LOW** | Polish, UI details | Loading spinners, button states | Manual or skip |

[Source: docs/sprint-artifacts/retrospectives/epic-3-retro-2025-11-25.md#Testing-Prioritization-Matrix-Proposed]

### Epic 4 Context

Epic 4 is "Data Upload & Processing Pipeline" and includes:
- CSV Upload UI (Story 4-1)
- Smart Column Mapping (Story 4-2)
- Chilean POS Format Detection (Story 4-3)
- Multi-Temporal Aggregation Pipeline (Story 4-6) - **CRITICAL testing priority**

The aggregation pipeline (Story 4-6) is marked as "Very High" complexity and involves 6 time dimensions with growth calculations. This is the "moat" feature and requires 100% test coverage for the math.

[Source: docs/sprint-artifacts/tech-spec-epic-4.md#Test-Strategy-Summary]

### Project Structure Notes

- **Target directory:** `docs/devops/testing/` (existing directory with TESTING_STRATEGY.md)
- **File naming:** UPPERCASE for emphasis documents (TESTING_PRIORITY_MATRIX.md)
- **Cross-references:** Update testing-strategy.md to link to new document

### References

- [Source: docs/sprint-artifacts/retrospectives/epic-3-retro-2025-11-25.md#Action-Items] - Action Item #1
- [Source: docs/sprint-artifacts/retrospectives/epic-3-retro-2025-11-25.md#What-Could-Be-Improved] - User feedback on testing time
- [Source: docs/architecture/testing-strategy.md] - Coverage targets (70% overall, 90% critical)
- [Source: docs/sprint-artifacts/tech-spec-epic-4.md#Test-Strategy-Summary] - Epic 4 testing priorities

## Dev Agent Record

### Context Reference

- docs/sprint-artifacts/stories/epic4/4-0-1-create-testing-priority-matrix.context.xml

### Agent Model Used

- Claude Opus 4.5 (claude-opus-4-5-20250929)

### Debug Log References

- Loaded Epic 3 retrospective for testing priority matrix proposal
- Loaded existing TESTING_STRATEGY.md to understand format and integration points
- Created comprehensive document with 4 priority levels, examples, Epic 4 priorities, and deferral guidance

### Completion Notes List

1. Created `docs/devops/testing/TESTING_PRIORITY_MATRIX.md` (564 lines)
   - Executive summary with user feedback quote from Epic 3 Retro
   - Priority Level Definitions: CRITICAL (100%), HIGH (80%), MEDIUM (60%), LOW (manual)
   - MasMeCrece-specific examples with code samples for each level
   - Epic 4 Testing Priorities section mapping stories to priority levels
   - Test Deferral Guidance with decision flowchart and checklist
   - Quick Reference section for at-a-glance use

2. Updated `docs/devops/testing/TESTING_STRATEGY.md`
   - Added priority-based testing principle in Key Principles section (line 21)
   - Added reference to Priority Matrix in Test Coverage Strategy section (line 1493)
   - Updated version history to 1.2 (line 1763)

3. All 6 acceptance criteria met with evidence:
   - AC#1: File exists at correct path ✅
   - AC#2: 4 priority levels with definitions and coverage targets ✅
   - AC#3: MasMeCrece examples (RLS, JWT, CSV, etc.) ✅
   - AC#4: Epic 4 priorities (aggregation CRITICAL, CSV HIGH, etc.) ✅
   - AC#5: Deferral guidance with flowchart and checklist ✅
   - AC#6: TESTING_STRATEGY.md updated with references ✅

### File List

**Created:**
- docs/devops/testing/TESTING_PRIORITY_MATRIX.md (564 lines)

**Modified:**
- docs/devops/testing/TESTING_STRATEGY.md (added references, updated version)
- docs/sprint-artifacts/sprint-status.yaml (status: ready-for-dev → in-progress → review)
- docs/sprint-artifacts/stories/epic4/4-0-1-create-testing-priority-matrix.md (tasks completed, status updated)

## Change Log

| Date | Author | Description |
|------|--------|-------------|
| 2025-11-25 | SM Agent | Story drafted from Epic 3 Retrospective Action Item #1 |
| 2025-11-25 | Dev Agent | Implementation complete - TESTING_PRIORITY_MATRIX.md created (564 lines), TESTING_STRATEGY.md updated, all 6 ACs met |
| 2025-11-25 | SM Agent | Senior Developer Review (AI) - ✅ APPROVED |

---

## Senior Developer Review (AI)

### Reviewer
Gabe (via SM Agent - Claude Opus 4.5)

### Date
2025-11-25

### Outcome
**✅ APPROVE**

**Justification:** All 6 acceptance criteria are fully implemented with clear evidence. All 22 tasks/subtasks verified as complete. Documentation quality is excellent - comprehensive, well-structured, and aligned with project standards. The single LOW severity finding (broken reference link) is non-blocking.

---

### Summary

Story 4-0-1 successfully delivers a comprehensive Testing Priority Matrix document that directly addresses Epic 3 Retrospective Action Item #1. The document provides clear guidance for developers to prioritize testing efforts, distinguishing between CRITICAL tests (security, data integrity) that must pass vs. LOW tests (UI polish) that can be deferred without blocking feature delivery.

**Key Deliverables:**
1. New document at `docs/devops/testing/TESTING_PRIORITY_MATRIX.md` (564 lines)
2. 4 priority levels with definitions, coverage targets, and examples
3. MasMeCrece-specific examples with actual code snippets
4. Epic 4 testing priorities mapped to stories
5. Decision flowchart and deferral guidance
6. Cross-references added to TESTING_STRATEGY.md

---

### Key Findings

#### HIGH Severity Issues
None.

#### MEDIUM Severity Issues
None.

#### LOW Severity Issues

| # | Issue | File | Recommendation |
|---|-------|------|----------------|
| L1 | Broken reference link to tech spec | TESTING_PRIORITY_MATRIX.md:551 | Path is `../../sprint-artifacts/tech-spec-epic-4.md` but should be `../../sprint-artifacts/stories/epic4/tech-spec-epic-4.md` |

---

### Acceptance Criteria Coverage

| AC# | Description | Status | Evidence |
|-----|-------------|--------|----------|
| AC1 | Document exists at `docs/devops/testing/TESTING_PRIORITY_MATRIX.md` | ✅ IMPLEMENTED | File exists, 564 lines |
| AC2 | 4 priority levels with definitions (CRITICAL/HIGH/MEDIUM/LOW) + coverage targets | ✅ IMPLEMENTED | Lines 35-41 (table), Lines 44-142 (detailed sections) |
| AC3 | MasMeCrece-specific examples for each level | ✅ IMPLEMENTED | Lines 166-308 (RLS, aggregation, CSV upload, validation, spinners) |
| AC4 | Epic 4 testing priorities documented | ✅ IMPLEMENTED | Lines 312-405 (CRITICAL: 4-6, HIGH: 4-1/4-2, MEDIUM: 4-3, LOW: 4-8/4-10) |
| AC5 | Deferral guidance (when to fix vs defer) | ✅ IMPLEMENTED | Lines 408-513 (criteria + flowchart + checklist) |
| AC6 | TESTING_STRATEGY.md updated with reference | ✅ IMPLEMENTED | Lines 21, 1493, 1763 |

**Summary:** 6 of 6 acceptance criteria fully implemented ✅

---

### Task Completion Validation

| Task | Status | Evidence |
|------|--------|----------|
| Task 1: Create TESTING_PRIORITY_MATRIX.md | ✅ VERIFIED | File exists at correct path |
| Task 1.1-1.3: Header, definitions table, coverage guidance | ✅ VERIFIED | Lines 1-18, 35-41, 145-163 |
| Task 2: MasMeCrece examples | ✅ VERIFIED | Lines 166-308 |
| Task 2.1-2.4: CRITICAL/HIGH/MEDIUM/LOW examples | ✅ VERIFIED | Code samples for each level |
| Task 3: Epic 4 testing priorities | ✅ VERIFIED | Lines 312-405 |
| Task 3.1-3.4: Epic 4 priorities by level | ✅ VERIFIED | Story mapping complete |
| Task 4: Test deferral guidance | ✅ VERIFIED | Lines 408-513 |
| Task 4.1-4.3: Fix/defer criteria + flowchart | ✅ VERIFIED | ASCII flowchart + 6-item checklist |
| Task 5: Update TESTING_STRATEGY.md | ✅ VERIFIED | References at lines 21, 1493 |
| Task 5.1-5.2: Philosophy + coverage alignment | ✅ VERIFIED | Key Principles + Coverage Strategy sections |
| Task 6: Validation and verification | ✅ VERIFIED | Format consistent, retro requirements met |

**Summary:** 22 of 22 tasks verified ✅ | 0 questionable | 0 falsely marked complete

---

### Test Coverage and Gaps

N/A - Documentation story. Validation is manual review of document content against acceptance criteria.

---

### Architectural Alignment

N/A - Infrastructure documentation story outside main Epic 4 feature architecture. Document content aligns with Epic 4 tech spec testing requirements (lines 1562-1739).

---

### Security Notes

N/A - Documentation story with no security implications.

---

### Best-Practices and References

- [TESTING_PRIORITY_MATRIX.md](docs/devops/testing/TESTING_PRIORITY_MATRIX.md) - New document created
- [TESTING_STRATEGY.md](docs/devops/testing/TESTING_STRATEGY.md) - Updated with references
- [Epic 3 Retrospective](docs/sprint-artifacts/retrospectives/epic-3-retro-2025-11-25.md) - Source of action item

---

### Action Items

**Advisory Notes:**
- Note: Consider fixing the broken tech spec reference link in TESTING_PRIORITY_MATRIX.md:551 in a future documentation update (LOW priority, non-blocking)
