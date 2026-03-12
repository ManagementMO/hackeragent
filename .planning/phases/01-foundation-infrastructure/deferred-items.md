# Deferred Items - Phase 01: Foundation & Infrastructure

## Out-of-Scope Issues

### 1. Pre-existing failing test in tests/test_pipeline/test_graph.py

**Discovered during:** Plan 01-03 overall verification
**Issue:** `tests/test_pipeline/test_graph.py::TestGetCheckpointer::test_get_checkpointer_returns_saver` fails with `TypeError: object _AsyncGeneratorContextManager can't be used in 'await' expression`
**Status:** Untracked file (not committed by any plan). Appears to be from an incomplete Plan 01-02 execution.
**Action needed:** Should be fixed when Plan 01-02 is executed/re-executed. The `get_checkpointer()` async context manager usage needs to be corrected.
