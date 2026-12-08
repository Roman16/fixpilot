# 003 — Filters for the Orders and Clients lists

## Goal
Let the shop owner narrow the Orders and Clients lists with a few filters. Orders: status, creation period, master. Clients: last visit, "has orders in progress". Filters combine with the existing search, are server-side (so pagination totals stay correct) and work on desktop and mobile. Design tokens, breakpoints and the 44px touch rule come from `specs/002-ui-redesign/spec.md` and are not repeated here.

## User-visible behavior

### Common
- A filter row sits under the search box of the list (rendered through a new `Table` `toolbar` slot).
- Filters live only in component state. There is no URL sync and no column sorting, and a reload resets them.
- Any filter change resets pagination to page 1. Filters are ANDed with each other and with search.
- When at least one filter is active, a row of removable chips shows them (one chip per filter dimension, e.g. "Статус: Нове, Виконане", "Період: 01.12–08.12", "Майстер: Олег"), followed by a "Скинути" button. Removing a chip clears that filter.
- **Desktop (≥ 768px):** the controls are inline in the row.
- **Mobile (< 768px):** the inline controls are hidden. A "Фільтри" button shows a badge with the active-filter count (number of chips). It opens a slide-up panel with the same controls (they apply immediately), plus "Скинути" and "Готово" in a sticky footer. The panel uses the `Modal` primitive rendered locally (focus trap, Escape, focus return). It is **not** registered in `modalMap`, because it is bound to live page state.
- **No results with active filters:** the empty state reads "Нічого не знайдено", and its action is "Скинути фільтри". That action clears both the filters and the search (Table `isFiltered` + `onClearSearch`). With search only (no filters), the current "Очистити пошук" behavior stays.
- **Accessibility:**
  - Every control is reachable by keyboard.
  - Toggle chips are `<button aria-pressed>`.
  - Groups have `role="group"` with a Ukrainian `aria-label`.
  - Chip remove buttons are labelled "Прибрати фільтр: <назва>".
  - Date inputs have visible "Від"/"До" labels.
  - Touch targets are ≥ `var(--touch-target)`.
- **Date bounds:** the "До" date input has `min` = the "Від" date. If "Від" is set later than "До", "До" is cleared, so the UI never sends an inverted range.

### Orders filters
- **Status:** multi-select toggle chips "Нове" / "Виконане" / "Архів" (group "Статус замовлення"). Nothing selected means all statuses.
- **Period by creation date:**
  - "Від"/"До" date inputs.
  - Presets: "Сьогодні" (today..today), "7 днів" (today−6..today), "30 днів" (today−29..today).
  - The presets use the browser's local date.
- **Master:** a `Select` (clearable, `ariaLabel="Майстер"`) filled from the existing `useEmployeesList()`. An order matches if any of its works is assigned to that employee. If the selected employee disappears from the list, the filter is cleared.
- The existing `?vehicleId=` page param keeps working. It is not a filter chip and is not reset by "Скинути".

### Clients filters
- **Last visit:** only one of these modes can be active at a time.
  - "Від"/"До" range, with presets "30 днів" (today−29..today) and "90 днів" (today−89..today).
  - Toggle "Давно не був (90+ днів)": no visit in the last 90 days, or never visited.
- **"В роботі":** toggle. Shows only clients that have at least one order with status `new`.

## API contract
Response shapes, status codes for valid requests, pagination (`page`, `limit`, `{data, pagination}`) and ordering (`-created_at, -id`) stay unchanged. All new params are optional. An empty value (`param=`) is treated as absent. Every query stays scoped to `request.user`. Error bodies are `{"message": "<uk>"}` with 400.

**Timezone rule:** date-only bounds are calendar days in `settings.TIME_ZONE` (`Europe/Kyiv`, DST-aware).
- `from=D` means `>= D 00:00 Kyiv`.
- `to=D` means `< (D+1) 00:00 Kyiv`.
- Both bounds are inclusive of the whole day.
- Dates must match `^\d{4}-\d{2}-\d{2}$` and be a valid calendar date.

### GET /api/orders
| Param | Format | Semantics | Invalid → 400 message |
|---|---|---|---|
| `status` | comma list of `new,completed,archived` (e.g. `status=new,archived`) | `status IN (...)` | "Некоректний статус замовлення" |
| `dateFrom`, `dateTo` | `YYYY-MM-DD` | `created_at` within the Kyiv-day bounds | "Некоректна дата"; if from > to: "Дата початку не може бути пізніше дати завершення" |
| `employeeId` | integer id | `EXISTS(OrderWork where order=pk and employee_id=id)` | non-numeric, unknown or another user's id: "Працівника не знайдено" |
| `vehicleId`, `search` | unchanged | unchanged (a non-digit `vehicleId` still returns an empty list, not 400) | — |

### GET /api/clients
| Param | Format | Semantics | Invalid → 400 message |
|---|---|---|---|
| `visitFrom`, `visitTo` | `YYYY-MM-DD` | `visit_at` within the Kyiv-day bounds; `visit_at IS NULL` is excluded when either bound is set | "Некоректна дата" / "Дата початку не може бути пізніше дати завершення" |
| `noVisitDays` | int 1..3650 | `visit_at IS NULL OR visit_at < (localdate − N + 1) 00:00 Kyiv` (exact complement of "last N days" = `visitFrom=today−N+1`) | "Некоректна кількість днів" |
| `inProgress` | `true` / `false` | `true` → `EXISTS(Order where client=pk, user=request.user, status='new', vehicle not null)`; `false` → no filter | "Некоректне значення фільтра" |
| `search` | unchanged | unchanged | — |

If both `noVisitDays` and `visitFrom`/`visitTo` are sent, they are ANDed. The UI never sends both.

**Why 400 instead of ignoring bad values:**
- An ignored bad value returns unfiltered data that looks filtered, which is a silent wrong answer.
- 400 matches how the API already rejects foreign ids (order create with a foreign `employeeId` returns 400).
- The UI only sends well-formed values, so users never see these errors.
- A foreign `employeeId` gets the same message as a missing one, so nothing leaks about other tenants.

**Efficiency:**
- Use `Exists` subqueries, not joins, so there are no duplicate rows and no `distinct`, and `count()` stays correct.
- Prefetching stays as it is now: works/materials for orders, vehicles for clients.
- The number of queries does not grow with the page size.

## Data model changes
- **Backend:** none, no migrations. The `crm_order_user_created_idx` index already covers the period filter.
- **New file:** `backend/apps/crm/filters.py` with param parsers. Proposed names:
  - `parse_date(params, name)`
  - `day_start(date)`
  - `parse_date_range(params, from_key, to_key)`
  - `parse_statuses(params)`
- **Frontend types:**
  - `IOrdersFilters { statuses: OrderStatus[]; dateFrom?: string; dateTo?: string; employeeId?: string }` in `src/types/order.d.ts`.
  - `IClientsFilters { visitFrom?: string; visitTo?: string; noVisitDays?: number; inProgress?: boolean }` in `src/types/client.d.ts`.
- **Services:** `getOrders(page, limit, search, vehicleId, filters?)` and `getClients(page, limit, search, filters?)` omit empty params and send statuses as a comma-joined string.
- **Hooks:** `useOrdersList(page, limit, search, vehicleId, filters)` and `useClientsList(page, limit, search, filters)` include `filters` in the `queryKey`.
- **Table:** new optional props `toolbar?: ReactNode` (rendered under the search input) and `isFiltered?: boolean`.

## Acceptance criteria
Tags: [P] pytest (`backend/tests/api/test_orders_filters.py`, `test_clients_filters.py`, using `tests/factories.py` and `contract/shapes.py`), [S] `scripts/check-filters.sh` (`npm run check:filters [-- --full]`), [M] manual check at 1440px and 390px. Times in [P] examples are UTC; Kyiv is UTC+3 in May.

### Orders API
1. [P] `status=new` returns only new orders. `status=new,archived` returns new and archived orders, not completed ones. `pagination.total` matches the filtered count.
2. [P] `status=bogus`, and `status=new,bogus`, return 400 "Некоректний статус замовлення". `status=` (empty) behaves as if absent.
3. [P] Period is inclusive in Kyiv time. Orders created at 2024-05-10T20:59:59Z (May 10, 23:59:59 Kyiv) and 2024-05-10T21:00:00Z (May 11, 00:00 Kyiv):
   - `dateFrom=2024-05-11&dateTo=2024-05-11` returns only the second order.
   - `dateTo=2024-05-10` returns only the first order.
   - `dateFrom` alone and `dateTo` alone work.
4. [P] `dateFrom=2024-13-01`, `dateFrom=10.05.2024`, `dateFrom=20240510` and `dateTo=abc` return 400 "Некоректна дата". `dateFrom=2024-05-12&dateTo=2024-05-11` returns 400 "Дата початку не може бути пізніше дати завершення".
5. [P] Master filter:
   - `employeeId=<own emp A>` returns the orders that have at least one work by A.
   - An order with two works by A appears once (`total` counts it once).
   - An order with works by A and B is included.
   - Orders without works by A are excluded.
6. [P] `employeeId` that belongs to `other_user`, a nonexistent id, or `abc` returns 400 "Працівника не знайдено".
7. [P] `status` + `dateFrom`/`dateTo` + `employeeId` + `search` + `vehicleId` + `page=2&limit=2` are all ANDed. `pagination` (`total`, `pages`, `page`) reflects the filtered set, and the order stays `-created_at, -id`. The existing `test_list_vehicle_filter_is_anded_with_search` still passes unchanged.
8. [P] Isolation: `other_user`'s orders that match every filter never appear. Filtered responses still pass `check(body, {"data": [ORDER_WITH_REFS], "pagination": PAGINATION})`.
9. [P] The query count with all filters is the same for 2 and 6 matching orders (`django_assert_num_queries`), so there is no N+1.

### Clients API
10. [P] `visitFrom`/`visitTo` are inclusive Kyiv days, using the same boundary pair as AC3 on `visit_at`. Clients with `visit_at=None` are excluded when either bound is set. `total` is correct.
11. [P] `noVisitDays=90` returns clients that never visited plus clients with `visit_at` before `(timezone.localdate() − 89) 00:00 Kyiv`. A client visited at exactly that instant is excluded, and is included by `visitFrom=<localdate−89>`. Tests compute dates relative to `timezone.localdate()`; there is no freezegun dependency.
12. [P] `noVisitDays` = `0`, `-5`, `abc` or `4000` returns 400 "Некоректна кількість днів". Malformed `visitFrom`/`visitTo` or an inverted range returns the same messages as AC4.
13. [P] `inProgress=true` returns only clients with an order of status `new` (and a non-null vehicle). Clients with only completed/archived orders, or with no orders, are excluded. A client with two new orders appears once. `inProgress=false` returns everyone. `inProgress=yes` returns 400 "Некоректне значення фільтра".
14. [P] `inProgress` + `visitFrom`/`noVisitDays` + `search` + pagination are ANDed, with correct totals. `other_user`'s matching clients never appear. Responses still match `CLIENT_LIST_ITEM`. Query count does not depend on the number of rows.

### Frontend: static checks
15. [S] These files exist: `src/app/components/filters/{FilterBar,FilterChip,ToggleChip,FilterPanel,DateRange}.tsx`, each with a colocated `*.module.scss`.
16. [S] Services:
    - `ordersService.ts` references `dateFrom`, `dateTo`, `employeeId`, `status` and `.join(',')`.
    - `clientsService.ts` references `visitFrom`, `visitTo`, `noVisitDays`, `inProgress`.
    - The hook `queryKey`s include `filters`.
17. [S] `Orders.tsx` uses `useEmployeesList`. Both pages pass `toolbar=` and `isFiltered=` to `Table`. Each page's filter-change handler calls `setPage(1)`.
18. [S] No URL sync and no sorting:
    - `Orders.tsx`, `Clients.tsx` and `src/app/components/filters/` contain no `useRouter`, `router.(push|replace)` or `history.(push|replace)State`.
    - Services and hooks contain no `sort|ordering`.
    - `src/app/components/modals/index.tsx` has no filter modal.
19. [S] Ukrainian a11y strings are present in the filter components or pages: `aria-pressed`, `role="group"`, "Статус замовлення", "Майстер", "Прибрати фільтр", "Фільтри", "Скинути", "Скинути фільтри", "Давно не був", "В роботі".
20. [S] Filter SCSS:
    - uses `var(--touch-target)` and `@include mobile`;
    - has no hardcoded colors, and no numeric `font-size`/`border-radius`/`z-index`.
    - `npm run check:redesign` AC4–AC6 still pass.
21. [S] `Table.tsx` declares `toolbar?:` and `isFiltered?:`, and contains "Скинути фільтри".
22. [S] `package.json` has no `jest|vitest|playwright|@testing-library`, and has a `check:filters` script.
23. [S] With `--full`: `npx tsc --noEmit` exits 0, `npm run build` exits 0, and eslint errors are ≤ the baseline recorded in plan step 0.

### Frontend: manual checklist (1440px and 390px)
24. [M] Orders, desktop:
    - Toggling statuses, presets, date inputs and master updates the list and resets to page 1.
    - Chips appear and remove their filter.
    - "Скинути" clears everything except `?vehicleId`.
    - Search and filters combine.
25. [M] Clients, desktop: the range/presets and "Давно не був" are mutually exclusive. "В роботі" works. Chips and reset work as in AC24.
26. [M] Mobile (390px):
    - The inline controls are hidden. "Фільтри" shows the correct badge count.
    - The panel slides up, traps focus, and closes on Escape and "Готово" with focus returning to the button.
    - "Скинути" in the panel works.
    - Controls are ≥ 44px. There is no horizontal scroll. Date inputs do not zoom iOS (16px).
27. [M] A filter combination with no matches shows "Нічого не знайдено" + "Скинути фільтри". Clicking it clears the filters and the search box, and the list returns.
28. [M] Keyboard only: Tab reaches every control, Space/Enter toggles chips (`aria-pressed` changes), and the screen-reader name of each control is Ukrainian.
29. [M] A reload resets all filters, and the URL never changes when filters change.

## Out of scope
- Filters on other pages (employees, payouts).
- An amount filter.
- URL/query-string persistence and saved filters.
- Column sorting.
- Multi-select master.
- Filtering by `closed_at`.
- Backend indexes on `visit_at` (add later if needed).
- Frontend test runner.

## Risks
- **R1 (timezone):** presets use the browser's local date, but the backend interprets dates in Kyiv. A browser in another timezone could be off by a day near midnight. This is acceptable for a single-shop CRM in Ukraine.
- **R2 (deleted employee):** if an employee is deleted while selected, the next fetch returns 400 (with a toast from the axios interceptor). Mitigation: the page clears `employeeId` when it is not in the employees list.
- **R3 (redesign check AC39):** `scripts/check-redesign.sh` AC39 asserts no diff in `backend`, `src/services`, `src/hooks` and `src/types` against `BASE_SHA`. It will fail during and after this feature unless it is run with a `BASE_SHA` after 003 lands. Do not edit that script for this; just note it.
- **R4 (Modal reuse):** an inline `Modal` with the default `ModalContext` gets `index` 0. If a global modal opens on top, both listen for Escape. In practice the panel is closed first. Verify in AC26.
- **R5 (live apply on mobile):** every toggle in the panel refetches. React Query placeholder data keeps the list stable, which is acceptable.

## Open decisions (defaults chosen, confirm if needed)
- **D1:** malformed values and foreign `employeeId` return 400 (chosen) rather than being ignored or returning an empty list.
- **D2:** `inProgress` counts only `new` orders with a vehicle, matching what the Orders list shows.
- **D3:** "Давно не був" is fixed at 90 days in the UI. The API accepts any `noVisitDays`.
- **D4:** the mobile panel applies changes live, with no Apply button. "Готово" only closes it.
- **D5:** desktop also shows the removable chips row (the controls and the chips both reflect state).
