VERDICT: SHIP

# Review: stefan-work / kim-work commute anchors

## Verification run by reviewer
- `cd backend && uv run pytest` -> 13 passed (2 unrelated starlette/anyio deprecation warnings).
- `cd frontend && npm run build` -> OK (tsc -b passes). `npm run lint` -> clean, rc=0.

## Spec conformance
- `backend/app/workplaces.py`: matches spec (Literal, DEFAULT_WORKPLACE, "TBD" addresses, docstring cross-references the frontend file).
- `models.py`: `Distances` has both `ge=0` minute fields, `work_minutes` gone. `Property.commute_to` is `exclude=True` with the default; `commute_minutes()` is a plain method, not a computed_field, so the response shape is unchanged. `scores.commute` uses it, and `overall` follows.
- `main.py`: `commute_to: Annotated[WorkPlace, Query()] = DEFAULT_WORKPLACE` gives a 422 on bad values. Matches are copied with `model_copy(update=...)` after filtering and before sorting, so `prop_results` is never mutated. The copy is shallow, but nothing writes to the shared `distances`, so that is fine. `total` is unchanged. The unknown-`sort` branch is left alone, as the spec asked.
- `data.py`: both fields set on each seed, with a TODO comment. `conftest.py`: 30 / 60 as specified.
- Frontend: `types.ts` mirrors models.py (Distances, WorkPlace, Filters.commuteTo). `workplaces.ts` matches the backend addresses. `api.ts` always sends `commute_to`. `App.tsx` defaults to stefan-work. FilterBar segmented control has aria-label/aria-pressed/title=address and comes before Sort by. AddRentalDialog has two required inputs, `form-grid-3` is dropped and no CSS was added. Card, Details and Table show both values.
- Docs: API_CONTRACT.md has the new param row, the example and the field notes. CLAUDE.md is updated too; it is gitignored, so it does not show in `git diff`, but the content is there.

## Tests
They test real behaviour, not just the surface. They cover all 6 spec cases plus `total`, POST excluding and ignoring `commute_to`, and a 422 when either minute field is missing. The sort test is well isolated: a rent window of 777_777 shuts out the seeds, and swapped minutes make the order flip. The no-mutation test does a kim-work GET and then a default GET. Expected values come from `score_between` and are also pinned as literals (85 / 38), so a change to the anchors would show up.

## Nits (non-blocking, optional)
1. `frontend/src/api.ts:81`: the comment example still says `["body", "distances", "work_minutes"]`. The spec said to remove every `work_minutes` reference, and changes.md says none remain. Change the example to `stefan_work_minutes`.
2. `backend/app/models.py` `commute_minutes()`: the `else` branch quietly treats any value that isn't stefan-work as kim-work. That is fine with a 2-value Literal, but if a third work place is added it would score wrong without any error. A dict lookup keyed by WorkPlace, or an explicit check, would fail loudly instead. Note this for the future only.

No security, performance or correctness problems found.
