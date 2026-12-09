# 003 — List filters: plan

**Rules for every step:**
- Every query is scoped to `request.user`.
- Frontend layering: service → hook → component.
- No new modal in `modalMap`.
- SCSS uses tokens and the `mobile`/`desktop` mixins from 002.
- The app builds and `pytest -q` is green after each step.
- Tests are written first, by the test-writer, and are never edited to make them pass.

**Verify:**
- **P** = `cd backend && DATABASE_URL=postgres://fixpilot:fixpilot@localhost:5432/fixpilot .venv/bin/pytest -q`
- **S** = `npm run check:filters` (`-- --full` adds tsc/build/eslint)
- **M** = browser checks at 1440px and 390px

## Steps

**0. Baseline** (no code changes)
- Record the HEAD SHA, the `npm run lint` error count (expected 41) and the current pytest pass count in a "Baseline" section at the bottom of this file.
- AC: 23. Verify: S.

**1. Failing tests (test-writer, before any code)** — needs tests
- `backend/tests/api/test_orders_filters.py` covers AC 1–9.
- `backend/tests/api/test_clients_filters.py` covers AC 10–14.
- Both use `OrderFactory`, `ClientFactory`, `EmployeeFactory`, `make_order`/`add_work`, `check` + `ORDER_WITH_REFS`/`CLIENT_LIST_ITEM`/`PAGINATION`, `msg()`, and the `other_user` fixtures. No changes to `factories.py` are expected.
- `scripts/check-filters.sh` is modelled on `scripts/check-redesign.sh`: the same `ok/bad/has/lacks/has_any` helpers and a `--full` mode. It covers AC 15–23.
- Add `"check:filters": "bash scripts/check-filters.sh"` to `package.json`.
- Verify: P and S fail for the right reasons; existing tests stay green.

**2. Backend: parsers + orders filter** — needs tests (step 1)
- New `backend/apps/crm/filters.py`:
  - strict `YYYY-MM-DD` regex + `date.fromisoformat`
  - `day_start(d)`: aware midnight in `timezone.get_current_timezone()`
  - range parser (`from` / `< to+1`, inverted → 400)
  - status list parser
  - all errors via `ValidationError("<uk message>")`
- `backend/apps/crm/views/orders.py` `OrderListView.get`:
  - Apply `status__in` and the `created_at` range.
  - Apply `employeeId`: first check `Employee.objects.filter(user=request.user, pk=id).exists()`, else 400; then `Exists(OrderWork.objects.filter(order=OuterRef("pk"), employee_id=id))`.
  - Keep `vehicleId`/`search` unchanged, and keep the prefetch and ordering.
- AC: 1–9. Verify: P.

**3. Backend: clients filter** — needs tests (step 1)
- `backend/apps/crm/views/clients.py` `ClientListView.get`:
  - `visitFrom`/`visitTo` range on `visit_at`.
  - `noVisitDays` (int 1..3650; `Q(visit_at__isnull=True) | Q(visit_at__lt=day_start(localdate − N + 1))`).
  - `inProgress` (`true` / `false`, else 400; `Exists(Order.objects.filter(user=request.user, client=OuterRef("pk"), status="new", vehicle__isnull=False))`).
  - Reuse the parsers from `filters.py`.
- AC: 10–14. Verify: P.

**4. Types, services, hooks**
- `src/types/order.d.ts`: `IOrdersFilters`.
- `src/types/client.d.ts`: `IClientsFilters`.
- `src/services/ordersService.ts`: `getOrders(..., filters?)`, omitting empty params and sending `status: statuses.join(',')`.
- `src/services/clientsService.ts`: `getClients(..., filters?)`.
- `src/hooks/orders/useOrdersList.ts` and `src/hooks/clients/useClientsList.ts`: add a `filters` arg and put it in the `queryKey`.
- AC: 16. Verify: S (+ tsc).

**5. Table slot + filtered empty state**
- `src/app/components/ui/Table/Table.tsx` (+ `table.module.scss`):
  - `toolbar?: ReactNode`, rendered under the search input inside `.searchBar`.
  - `isFiltered?: boolean`: when true and there is no data, show "Нічого не знайдено" / "Спробуйте змінити пошуковий запит або фільтри." with the action "Скинути фільтри". The action calls the existing `handleClearSearch`, which clears the internal query and calls `onClearSearch`.
- AC: 21, 27. Verify: S, M.

**6. Shared filter primitives** in `src/app/components/filters/` (each `.tsx` + `.module.scss`)
- `ToggleChip`: `<button type="button" aria-pressed>`, ≥ `var(--touch-target)`.
- `FilterChip`: a removable active-filter chip; its remove button has `aria-label="Прибрати фільтр: …"`.
- `DateRange`: "Від"/"До" `Input type="date"`, `min`/`max` guard, and preset `ToggleChip`s passed in as `{label, from, to}[]`. Dates are computed with dayjs (`YYYY-MM-DD`). Wrapped in `role="group"` + `aria-label`.
- `FilterPanel`: the local `Modal` with `headerText="Фільтри"` and footer "Скинути" / "Готово"; a slide-up sheet class on mobile.
- `FilterBar`, with props `controls`, `chips`, `activeCount`, `onReset`:
  - desktop: inline controls;
  - mobile: a "Фільтри" button with a count badge that opens `FilterPanel`;
  - a chips row + "Скинути" when `activeCount > 0`.
- Export them from a barrel `src/app/components/filters/index.ts`. Do not add them to the `ui` barrel; they are composites.
- AC: 15, 19, 20. Verify: S.

**7. Orders integration**
- `src/app/(protected)/orders/Orders.tsx` (+ `orders.module.scss` if needed):
  - `filters` state and a `handleFiltersChange` that calls `setPage(1)`.
  - Status chips, a `DateRange` with presets Сьогодні / 7 днів / 30 днів, and a master `Select` from `useEmployeesList()` (clear `employeeId` if it is missing from the list).
  - Chips with labels via `dayjs` `DD.MM`.
  - `toolbar={<FilterBar …/>}`, `isFiltered={activeCount > 0}`, and `onClearSearch` resets search + filters + page.
  - `?vehicleId` stays as it is.
- AC: 17, 18, 24, 27. Verify: S, M.

**8. Clients integration**
- `src/app/(protected)/clients/Clients.tsx` (+ `clients.module.scss` if needed):
  - The same pattern as step 7.
  - Last-visit `DateRange` with presets 30 / 90 днів, plus a `ToggleChip` "Давно не був (90+ днів)". The two are mutually exclusive: setting one clears the other.
  - `ToggleChip` "В роботі".
- AC: 17, 18, 25, 27. Verify: S, M.

**9. Mobile panel + a11y pass**
- Tune the `FilterPanel`/`FilterBar` SCSS:
  - safe-area inset, sticky footer, 16px inputs on mobile, no horizontal scroll;
  - focus return to the "Фільтри" button;
  - a badge `aria-label` such as "Активних фільтрів: N".
- Check the Escape interplay with global modals (R4).
- AC: 20, 26, 28. Verify: M (+ S).

**10. Final checks**
- `npm run check:filters -- --full` and full pytest.
- `npm run check:redesign` (AC4–AC6 must pass; AC39 is expected to fail, see spec R3).
- The manual checklist (AC 24–29) at 1440px and 390px.
- Add a one-line pointer to 003 in the E6/E15 rows of `specs/001-django-backend-migration/spec.md`.
- AC: 22, 23, 29, all. Verify: P, S, M.

## Baseline
_(filled in step 0)_
