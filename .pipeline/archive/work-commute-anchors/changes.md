# Changes (Coder)

Backend
- app/workplaces.py (new): WorkPlace Literal, DEFAULT_WORKPLACE, WORKPLACE_ADDRESSES ("TBD").
- app/models.py: Distances has stefan_work_minutes + kim_work_minutes (work_minutes removed); Property gets excluded `commute_to` field and `commute_minutes()` method; scores.commute uses it.
- app/main.py: `commute_to` query param (Literal -> 422 on invalid); matched properties are copied with model_copy(update=...) before sorting. Unknown-sort bug left untouched.
- app/data.py: seeds use both fields (kim = stefan, TODO comment).
- tests/conftest.py: new_property distances updated (30 / 60).

Frontend
- types.ts (WorkPlace, Distances, Filters.commuteTo), new workplaces.ts, api.ts (always sends commute_to), App.tsx default, FilterBar "Commute to" segmented control, AddRentalDialog two inputs (form-grid-3 dropped), Card/Details/Table show both minutes.

Docs: API_CONTRACT.md, CLAUDE.md updated.

Results: backend `uv run pytest` 4 passed; frontend `npm run build` OK; `npm run lint` clean. No work_minutes references remain.
Smoke check via TestClient: default / kim-work -> 200, nonsense -> 422.

Tester focus: new tests/test_commute_to.py (spec cases 1-6); store not mutated; commute_to absent from JSON; POST missing a minute field -> 422.
