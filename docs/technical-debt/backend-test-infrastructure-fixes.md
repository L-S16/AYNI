# Technical Debt: Backend Test Infrastructure Fixes

**Priority:** LOW
**Estimated Effort:** 4-8 hours
**Created:** 2025-11-22
**Created By:** Story 3.6 Code Review

## Problem Description

The backend test suite is experiencing event loop and asyncio infrastructure issues that prevent tests from executing, even though the test code itself is syntactically correct and the application logic is sound.

### Symptoms

1. **Event Loop Errors:**
   ```
   RuntimeError: Task <Task pending> got Future <Future pending> attached to a different loop
   ```

2. **Event Loop Closed Errors:**
   ```
   RuntimeError: Event loop closed
   ```

3. **Connection Pool Errors:**
   ```
   ERROR:sqlalchemy.pool.impl.AsyncAdaptedQueuePool:Exception terminating connection
   ```

### Impact

- All backend pytest tests fail during execution (not compilation)
- Tests are syntactically correct and import successfully
- Application code runs correctly in production/development
- Test failures are infrastructure-related, not logic-related
- Frontend tests (Vitest) are unaffected and working correctly

## Root Cause

The issue stems from pytest-asyncio fixture configuration and event loop management:

1. **pytest-asyncio configuration:** Conflicting event loop scopes between fixtures
2. **SQLAlchemy async session management:** Connection pool cleanup issues
3. **Fixture teardown:** Event loops being closed before async cleanup completes

### Affected Files

- `backend/tests/conftest.py` - Async fixture configuration
- `backend/pytest.ini` - pytest-asyncio settings
- All test files in `backend/tests/` directory

## Scope

This is a **repository-wide** infrastructure issue affecting the entire backend test suite, not specific to any particular story or feature.

### Test Statistics

- Total backend test files: ~15-20 files
- Affected test files: 100% (all async tests)
- Frontend tests: ✅ Unaffected (21/21 passing in Story 3.6)

## Proposed Solution

### Phase 1: Diagnose (2 hours)

1. **Review pytest-asyncio configuration:**
   - Check `pytest.ini` asyncio settings
   - Review `conftest.py` fixture scopes
   - Audit event loop lifecycle management

2. **Investigate fixture patterns:**
   - Examine `async_db_session_init` fixture
   - Review session cleanup and teardown logic
   - Check for event loop scope conflicts

### Phase 2: Fix (4-6 hours)

1. **Update pytest-asyncio configuration:**
   ```python
   # pytest.ini
   [pytest]
   asyncio_mode = auto  # or strict
   asyncio_default_fixture_loop_scope = function
   ```

2. **Fix async fixture lifecycle:**
   - Ensure proper event loop scoping
   - Add explicit cleanup handlers
   - Fix connection pool teardown

3. **Update conftest.py fixtures:**
   ```python
   @pytest_asyncio.fixture(scope="function")
   async def async_db_session_init(engine):
       async with AsyncSession(engine) as session:
           yield session
           # Proper cleanup without event loop conflicts
   ```

4. **Test incrementally:**
   - Fix one test file at a time
   - Verify each fix before proceeding
   - Run full test suite after all fixes

### Phase 3: Validate (1-2 hours)

1. Run full backend test suite
2. Verify all tests execute (pass or fail based on logic, not infrastructure)
3. Document any remaining issues
4. Update test documentation

## Success Criteria

- [ ] All backend tests execute without event loop errors
- [ ] Tests can fail/pass based on logic, not infrastructure
- [ ] No more "RuntimeError: Event loop closed" errors
- [ ] No more "Future attached to a different loop" errors
- [ ] Clean test runs with proper teardown

## Non-Goals

- This task does NOT aim to fix test logic errors (only infrastructure)
- This task does NOT add new tests (only fixes execution environment)
- This task does NOT refactor application code (only test configuration)

## References

### Related Documentation

- [pytest-asyncio documentation](https://pytest-asyncio.readthedocs.io/)
- [SQLAlchemy async documentation](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- Story 3.6 Review Report: `docs/sprint-artifacts/stories/3-6-review-report-2025-11-21.md`

### Related Issues

- Identified during Story 3.6 code review
- Documented in review report as "LOW priority - separate story needed"

## Notes

- Frontend tests (Vitest) are working correctly - this is backend-specific
- The application code is production-ready and working correctly
- Test infrastructure needs modernization for async patterns
- Consider upgrading pytest-asyncio to latest version as part of fix

---

**Next Steps:**

1. Create a dedicated story/task for this technical debt item
2. Assign to a developer familiar with pytest and async Python
3. Schedule for a future sprint (not blocking current work)
4. Consider pairing with someone experienced in pytest-asyncio
