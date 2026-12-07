# Spec: two pinned work places (stefan-work / kim-work) driving the commute score

Feature request (verbatim): "I want to add 2 address that will be pinned as stefan-work and kim-work. these addresses will be used to deteremine the commute score depending on which I pick, stefan-work or kim-work"

## OPEN QUESTIONS

**RESOLVED (2026-12-06):** The owner answered "use the defaults". Every question below is settled by its **(default)** answer (including Q8: the Coder implements the backend too). There are no open questions left; proceed. Note: where the spec says "`frontend/src/types.ts`'s neighbour", it means `frontend/src/workplaces.ts`.

Answer these before coding. The design below assumes the **(default)** answer in each case; if the answer differs, the design must be revised.

1. **How is commute time to each work place obtained?** Today nothing is geocoded or routed: commute is a hand-entered integer, `distances.work_minutes`, on each listing, and `scores.commute = score_between(work_minutes, 20, 85)`. Calculating minutes from addresses would need an external routing/geocoding API (keys, network calls, cost), which the repo has none of. **(default)** Keep commute hand-entered: replace `work_minutes` with two hand-entered fields, `stefan_work_minutes` and `kim_work_minutes`. The two work addresses are labels shown in the UI and are not used in any calculation.
2. **What are the two actual street addresses?** Not given. **(default)** Use placeholder constants, `"TBD"`, for the Coder to leave in place for the owner to fill in.
3. **What does "pinned" mean?** (a) saved/fixed as named constants, or (b) drawn as pins on the Map view? (b) needs latitude/longitude for each work place. **(default)** (a) only. No map changes.
4. **Where are the work places configured?** **(default)** Hard-coded constants in a new backend module `backend/app/workplaces.py`, mirrored by a frontend constant. Not editable in the UI ("Settings" stays a placeholder) and no new endpoint.
5. **Which work place is selected by default**, and does the choice persist across reloads? **(default)** `stefan-work`, held in React state only (resets on reload), just like the other filters.
6. **Commute minutes for the 3 seed listings in `backend/app/data.py`** to the second work place are unknown. **(default)** Each seed's current `work_minutes` value goes into `stefan_work_minutes`, and `kim_work_minutes` gets the same value, with a `# TODO: real minutes` comment on each.
7. **Is `kim_work_minutes` / `stefan_work_minutes` required when adding a rental?** **(default)** Both required, `ge=0`, the same as `work_minutes` today.
8. **Who writes the backend?** CLAUDE.md and the owner's memory say the backend is Stefan's learning project: give hints, not code, unless asked. **(default)** The pipeline was asked to build the feature, so the Coder implements the backend too. If not, the Coder does only the frontend and the backend section below becomes the owner's to-do list.

## Summary of behaviour (with the default answers)

- Two named work places: `stefan-work` and `kim-work`.
- Every listing stores hand-entered commute minutes to each: `distances.stefan_work_minutes`, `distances.kim_work_minutes` (these replace `distances.work_minutes`).
- `GET /api/properties` takes a new query param `commute_to` (`stefan-work` | `kim-work`, default `stefan-work`). `scores.commute` and so `overall`, and also sorting by `commute`/`overall`, use the minutes for the chosen work place.
- The UI gets a "Commute to" picker in the filter bar. Changing it re-fetches, like any filter.
- The scoring anchors (`COMMUTE_BEST_MINUTES`, `COMMUTE_WORST_MINUTES`) are shared by both work places and stay unchanged.

## Backend

### New file `backend/app/workplaces.py`

```python
from typing import Literal

WorkPlace = Literal["stefan-work", "kim-work"]

DEFAULT_WORKPLACE: WorkPlace = "stefan-work"

# Street address of each work place. Display only: commute minutes are hand-entered per listing.
WORKPLACE_ADDRESSES: dict[WorkPlace, str] = {
    "stefan-work": "TBD",
    "kim-work": "TBD",
}
```

Copy the module-docstring and comment style from `backend/app/scoring.py`.

### `backend/app/models.py`

- `Distances`: remove `work_minutes`. Add `stefan_work_minutes: int = Field(ge=0)` and `kim_work_minutes: int = Field(ge=0)`. Keep `grocery_miles` and `park_miles` as they are.
- `Property` (not `PropertyCreate`, since clients do not choose this when creating): add
  `commute_to: WorkPlace = Field(default=DEFAULT_WORKPLACE, exclude=True)`.
  It is excluded from the JSON, the same mechanism as `neighborhood_score`.
- `Property.scores`: commute = `score_between(minutes, COMMUTE_BEST_MINUTES, COMMUTE_WORST_MINUTES)` where `minutes` is `self.distances.stefan_work_minutes` if `self.commute_to == "stefan-work"`, else `self.distances.kim_work_minutes`. Add a small method or property, `commute_minutes`, for the lookup. It is a plain method and NOT a `computed_field`, so the response shape does not change. `overall` is unchanged in code; it follows `scores`.
- `post_property` still does `Property(**dict(new_property))`. `commute_to` takes its default, which is fine because it is never output.

### `backend/app/main.py` — `get_property`

- Add the param `commute_to: Annotated[WorkPlace, Query()] = DEFAULT_WORKPLACE`. An invalid value returns 422 automatically through the `Literal`.
- After filtering and before sorting, replace each matched property with `p.model_copy(update={"commute_to": commute_to})`. **Do not mutate the stored objects in `prop_results`**: they are shared across requests and with tests.
- Sorting and response building work as before, on the copied list. `total` is still `len(prop_results)`.
- Out of scope: leave the existing `else:` branch for an unknown `sort` exactly as it is, even though it is buggy (`new_list_sorted` is unbound). Do not refactor it.

### `backend/app/data.py`

In each seed, replace `work_minutes=X` with `stefan_work_minutes=X, kim_work_minutes=X,  # TODO: real minutes` (see OQ 6).

### Tests

- `backend/tests/conftest.py`: in the `new_property` fixture, change `distances` to `{"stefan_work_minutes": 30, "kim_work_minutes": 60, "grocery_miles": 0.5, "park_miles": 1.2}`.
- New file `backend/tests/test_commute_to.py`. Follow the style of `backend/tests/test_post_property.py` (the `client` and `new_property` fixtures, the `ALL_PROPERTIES` params dict, and arrange/act/assert spacing). Cases:
  1. `commute_to` absent: the commute score uses `stefan_work_minutes`. Post the fixture (30 min → `score_between(30,20,85)` = 85) and check that the GET result's `scores.commute == 85`.
  2. `commute_to=kim-work`: the same property scores from 60 min (= 38). Check that `overall` changes accordingly (compare it with the absent case).
  3. `commute_to=nonsense` returns 422.
  4. `sort=commute&commute_to=kim-work` orders by the kim-based score. Post two properties with swapped stefan/kim minutes and different addresses, then check that the order flips between the two `commute_to` values.
  5. Store not mutated: after a `kim-work` GET, a GET without `commute_to` returns stefan-based scores again.
  6. Response shape: `distances` contains both minute fields and no `work_minutes`. The `commute_to` key is absent from each result.
- Existing tests in `test_post_property.py` must still pass with no other edits.

## Frontend

### `frontend/src/types.ts` (keep in sync with models.py)

- `Distances`: replace `work_minutes` with `stefan_work_minutes: number` and `kim_work_minutes: number`.
- Add `export type WorkPlace = 'stefan-work' | 'kim-work'`.
- `Filters`: add `commuteTo: WorkPlace`.

### New constants: put them in `frontend/src/types.ts`'s neighbour `frontend/src/workplaces.ts`

```ts
import type { WorkPlace } from './types'
export const WORKPLACES: { value: WorkPlace; label: string; address: string }[] = [
  { value: 'stefan-work', label: 'Stefan', address: 'TBD' },
  { value: 'kim-work', label: 'Kim', address: 'TBD' },
]
```
The addresses must match `backend/app/workplaces.py` (add a comment saying so).

### `frontend/src/api.ts` — `buildQuery`

Always send `commute_to: filters.commuteTo`. It always has a value, unlike `cats_allowed`.

### `frontend/src/App.tsx`

`DEFAULT_FILTERS.commuteTo = 'stefan-work'`. The "Clear filters" handler spreads `DEFAULT_FILTERS`, so it resets the selection too, which is fine. No other changes are needed, because the fetch effect already depends on `filters`.

### `frontend/src/components/FilterBar.tsx`

Add a "Commute to" control in `filter-row-secondary`, before "Sort by". Copy the **View** segmented control (`segmented` / `segment` / `aria-pressed`) and use `WORKPLACES`. Each button's label is `label`, and its `title` is the address. `onClick` → `patch({ commuteTo: value })`. Use `aria-label="Commute to"` on the group.

### `frontend/src/components/AddRentalDialog.tsx`

- In `FormState` / `EMPTY_FORM`, replace `work_minutes` with `stefan_work_minutes: ''` and `kim_work_minutes: ''`.
- In `toPayload`, the `distances` object gets both fields as `Number(...)`.
- In the "Distances" fieldset, replace the single "Work (min)" input with two inputs with the same attributes: "Stefan work (min)" (`bind('stefan_work_minutes')`) and "Kim work (min)" (`bind('kim_work_minutes')`). The grid becomes 4 fields: keep the `form-grid` class and drop `form-grid-3` unless a 4-column class already exists in `App.css`. Do not add CSS.

### Displaying minutes: `PropertyCard.tsx`, `PropertyDetails.tsx`, `PropertyTable.tsx`

Show both values and drop the single "Work" entry, so no new props are needed:
- Card `distance-list`: replace the Work row with two rows labelled "Stefan work" and "Kim work" (same 🚗 icon and `formatMinutes`).
- Details `dialog-facts`: replace `Work` with two entries, `Stefan work` and `Kim work`.
- Table: replace the `Work` column with two columns, `Stefan` and `Kim` (`className="num"`).
- The `scores.commute` display stays as it is (it already reflects the selection from the server).

## Docs

- `frontend/API_CONTRACT.md`: add the `commute_to` row to the query-params table (type string, `stefan-work` | `kim-work`, optional, default `stefan-work`, always sent by the UI, and it drives `scores.commute`, `overall` and commute/overall sorting). Update the example `distances` and the field note on `work_minutes`.
- `CLAUDE.md`: in "Scoring" and the contract rules, mention that `scores.commute` depends on the `commute_to` query param via the excluded `Property.commute_to` field set with `model_copy` in the endpoint, and that the work places live in `backend/app/workplaces.py`.

## Edge cases the implementation must handle

- `commute_to` missing → default `stefan-work`. Invalid → 422 (do not silently fall back).
- Never mutate objects in `prop_results` while handling GET (concurrent requests and the test fixture rely on this).
- `commute_to` must not appear in the GET or POST response JSON. A POST body that includes `commute_to` is ignored (it is not a `PropertyCreate` field).
- `total` is unaffected by `commute_to`.
- A POST without either minute field → 422 (the existing `errorMessage` in `api.ts` already shows the field path).
- `npm run build` and `npm run lint` must pass. Remove every `work_minutes` reference (search for it).

## Not in scope (do not add)

Geocoding or routing, map pins for work places, editing work places in the UI or a Settings page, persisting the selection, per-work-place scoring anchors, and fixing the unknown-`sort` bug.
