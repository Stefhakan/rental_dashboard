RESULT: PASS

- `cd backend && uv run pytest`: 61 passed (53 from coder + 8 new in tests/test_ors_edge_cases.py).
- `cd frontend && npm run build`: OK.
- Spec edge-case checklist covered. Gaps added: one-of-lat/lon supplied (overwritten on geocode success, client value kept on failure), 0 minutes valid, 0 seconds rounds to 0, negative minutes -> 422 list detail with no ORS calls, failed POST saves nothing, response contains no key.
- No network, no secrets file, no env printing, script not run against real data.py.
