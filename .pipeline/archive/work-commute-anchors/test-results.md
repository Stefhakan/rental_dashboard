RESULT: PASS

Backend: `cd backend && uv run pytest` -> 13 passed (4 existing + 9 new), 2 unrelated deprecation warnings.
Frontend: `npm run build` (tsc -b && vite build) -> OK.

New file backend/tests/test_commute_to.py:
- test_default_uses_stefan_minutes (spec 1: commute 85)
- test_kim_work_uses_kim_minutes_and_changes_overall (spec 2: commute 38, overall lower)
- test_invalid_commute_to_returns_422 (spec 3)
- test_sort_by_commute_follows_commute_to (spec 4: order flips)
- test_get_does_not_mutate_store (spec 5)
- test_response_shape (spec 6: both minute fields, no work_minutes, no commute_to)
- test_total_unaffected_by_commute_to
- test_post_response_excludes_commute_to_and_ignores_body_value
- test_post_missing_minutes_field_returns_422 (each of the two fields)
