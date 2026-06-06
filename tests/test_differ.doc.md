# `test_differ.py`

Unit tests for the IBD differ engine.

## Scenarios Covered
1. `test_function_added` — single new function
2. `test_function_removed` — function deletion
3. `test_parameter_changed` — argument list change on existing function
4. `test_class_rename_and_import_change` — fixture-based end-to-end test
5. `test_nested_function_change` — method parameter change inside class

## Fixtures
- `tests/fixtures/before.py` / `after.py` — realistic before/after refactor
