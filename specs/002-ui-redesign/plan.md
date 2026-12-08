# 002 — UI redesign: plan

**Rules for every step:**
- The app must build after each step.
- Touch only frontend files.
- Never edit `src/services`, `src/hooks` or `src/types`.
- Keep modal registration intact: `ModalType` + `modalMap`.

**Tests:** the frontend has no test runner and none will be added. The **Verify** line of each step names the check:
- **S** = script: `npx tsc --noEmit`, `npm run build`, `npm run lint`, or the greps in spec.md
- **M** = manual browser check at 1440px and 390px

## Steps

**0. Baseline** (no code changes)
- Record the base commit SHA, the `npm run lint` error count, and the output of the 4 greps from spec.md. Write them in the "Baseline" section below.
- AC: 37, 39. Verify: S.

**1. Tokens, breakpoints, global reset**
- Create `src/styles/_tokens.scss` with all tokens on `:root` and the D3 palette.
- Create `src/styles/_breakpoints.scss` with the `mobile` and `desktop` mixins.
- Create `src/styles/_legacy-aliases.scss`, which maps the old variable names to the new tokens. It is temporary, so the app keeps working until step 16.
- Rewrite `src/styles/global.scss`:
  - use `100dvh` and drop `100vw`
  - 15px base
  - `:focus-visible` ring
  - `.sr-only`
  - scrollbar colors from tokens
  - remove the dead `--company-logo` rule
  - remove the `themes/index` import
- `src/app/layout.tsx`: set `lang="uk"` and switch the Toaster styles to `var(--…)`.
- If `@use` of shared partials does not resolve from modules, add `sassOptions.loadPaths` in `next.config.ts` (R5).
- AC: 1, 3, 6 (partial), 28. Verify: S (build, AC1 grep) and M (no-flash check).

**2. Button**
- Variants `default|primary|ghost|danger` and a size for icon-only buttons.
- Icon-only props type requires `aria-label`. Ghost buttons use text-secondary.
- 44px tall on mobile; disabled styles from tokens.
- Then fix every caller that `tsc` flags. Expected: `Orders.tsx`, `Clients.tsx`, `clients/components/Vehicles.tsx`, `employees/components/EmployeeItem.tsx`, `OrderForm.tsx`, `Works.tsx`, `Materials.tsx`.
- Files: `ui/Button/Button.tsx`, `button.module.scss`, plus those callers.
- AC: 8, 10 (partial), 11. Verify: S (tsc).

**3. Form primitives and new primitives**
- Input, Textarea, Select, Autocomplete, FileUploader, Pagination, Price and Loader: tokens, error state with `aria-invalid`/`aria-describedby`.
- Select:
  - label `htmlFor`
  - keyboard trigger (Enter/Space/Escape), focusable options
  - clear button `aria-label="Очистити"`
- Pagination: `<nav>`, prev/next labels, `aria-current`.
- Add `ui/Skeleton`, `ui/EmptyState`, `ui/StatusPill` and `ui/FormError`, each with a SCSS module, and export them from `ui/index.ts`.
- Files: `src/app/components/ui/**`, `ClientAutocomplete/*`.
- AC: 9, 10, 11, 21 (pill visuals). Verify: S (tsc, grep of Pagination/Select labels) and M (keyboard on Select).

**4. Modal shell**
- `role="dialog"`, `aria-modal`, `aria-labelledby`.
- Escape and overlay click close the top-most modal only.
- Focus trap and focus return; close button `aria-label="Закрити"`.
- Apply the `zIndex` prop and lock body scroll.
- Full-screen on mobile with sticky header and footer slots.
- Files: `ui/Modal/Modal.tsx`, `modal.module.scss`, `modals/index.tsx` (pass `onClose` / top-most flag if needed).
- AC: 12, 13. Verify: M.

**5. Confirm with danger variant**
- Add `openConfirm(text, options?)` in `src/store/modalStore.ts`.
- `ConfirmActionModal`: danger button, initial focus on "Скасувати", cancel on dismiss.
- Pass `{variant: 'danger'}` from all 4 callers.
- Files: `modalStore.ts`, `ConfirmActionModal/*`, `Orders.tsx`, `Clients.tsx` (2 calls), `Employees.tsx`.
- AC: 14. Verify: S (tsc) and M.

**6. Sidebar, mobile navigation, app shell**
- Desktop sidebar: active state with `aria-current` and visible logout `<button>`.
- Mobile: bottom nav and top bar with a logout icon button; remove the burger.
- Remove `ThemeToggle` usage.
- Pad the content so the bottom nav never covers it.
- Restyle `Heading`.
- Files: `layout/Sidebar/Sidebar.tsx`, `sidebar.module.scss`, `components/NavLink.tsx`, `(protected)/layout.tsx`, `layout/Heading/*`, `global.scss` (`.protected-page`, `.content`).
- AC: 15, 16, 11. Verify: M.

**7. Table**
- Table roles and an expander `<button aria-expanded aria-controls>`.
- `Column.mobile` and card layout below 768px.
- Skeleton on first load, non-blocking refetch indicator.
- `emptyState` and `onClearSearch` props; search field gets an accessible label.
- Files: `ui/Table/Table.tsx`, `table.module.scss`.
- AC: 17, 18, 19, 20 (mechanism). Verify: S (tsc) and M.

**8. Orders page**
- Mobile mapping for the columns.
- `StatusCell` becomes `StatusPill`: a `<button>` for `new` with `aria-label` and `aria-busy`.
- Empty state that opens `orderModal`; labelled actions.
- Restyle `OrderDetails` to stack on mobile.
- Files: `(protected)/orders/Orders.tsx`, `page.tsx`, `components/StatusCell.tsx`, `components/OrderDetails.tsx`, `orders.module.scss`.
- AC: 10, 18, 20, 21. Verify: M.

**9. Clients page**
- Mobile mapping for the columns.
- Empty state that opens `clientModal`.
- Vehicle items become link/button elements; labelled actions.
- Files: `(protected)/clients/Clients.tsx`, `page.tsx`, `components/Vehicles.tsx`, `clients.module.scss`.
- AC: 10, 18, 20, 31. Verify: M.

**10. Employees page**
- Shared Skeleton in `EmployeeSkeleton`.
- `EmptyState` replaces or restyles `AddEmployee`.
- Payout toggle becomes `<button aria-expanded>`.
- Responsive cards; token styles for the payouts and employee modals.
- Files: `(protected)/employees/**`, `modals/PayoutsModal/*`, `modals/EmployeeModal/*`.
- AC: 19, 20, 30. Verify: M.

**11. OrderForm**
- Zod schema with `zodResolver`: client and vehicle required, `≥ 0` numbers, Ukrainian messages.
- 3 sections, each a `fieldset`/`section` with a heading.
- Sticky footer with the total.
- Inline errors; focus the first error.
- "Виконано" calls `handleSubmit(v => onSubmit({...v, status: 'completed'}))`.
- Delete-row buttons always visible and labelled.
- Rows become stacked cards on mobile.
- Files: `forms/OrderForm/OrderForm.tsx`, `orderForm.module.scss`, `components/Works.tsx`, `Materials.tsx`, `WorkAutocomplete.tsx`, `MaterialAutocomplete.tsx`, `ClientAutocomplete/*` (error prop), `modals/OrderModal/*`.
- AC: 22, 23, 24, 25, 26. Verify: S (tsc, `.delete` opacity grep) and M.

**12. Error surfacing in modals**
- On API failure: keep the modal open and render `FormError` with the server message.
- Remove `console.error`. Show no extra toast.
- Files: `modals/OrderModal/OrderModal.tsx`, `ClientModal/ClientModal.tsx`, `EmployeeModal/EmployeeModal.tsx`, `VehiclesModal/VehiclesModal.tsx` (+ `forms/VehicleForm/VehicleForm.tsx`, which has its own `catch`).
- AC: 27. Verify: M.

**13. Remaining forms, settings, auth**
- Restyle with tokens: `ClientForm`, `EmployeeForm`, `VehicleForm`, `ProfileForm`, `ServiceTemplatesSettingsForm` (this fixes its undefined vars), `LoginForm`, `RegistrationForm`.
- Settings tabs become an accessible tablist.
- `.auth-page` and `AuthDetails` styles use tokens; `not-found` page too.
- Files: `src/app/components/forms/**` (except OrderForm), `(protected)/settings/*`, `(auth)/**`, `global.scss`, `src/app/not-found.tsx`.
- AC: 4 (partial), 5 (partial), 29, 34. Verify: S (AC4 grep for the settings and templates vars) and M.

**14. Landing**
- `landing.scss` uses tokens and mixins; content unchanged.
- CTA `Link`s are styled as buttons, with no nested `<button>`.
- Background handled per D2.
- Files: `components/Landing/Landing.tsx`, `landing.scss`.
- AC: 32. Verify: M.

**15. Share page**
- Remove the local custom properties and `prefers-color-scheme`; use global tokens.
- Natural page scroll; card layout on mobile.
- Files: `app/share/[token]/page.tsx`, `share.module.scss`.
- AC: 33. Verify: S (grep `--` definitions and `prefers-color-scheme` in that file) and M.

**16. Cleanup: remove theme code and legacy names**
- Delete `src/styles/themes/` (`index`, `light`, `dark`), `src/styles/variables.scss`, `src/styles/_legacy-aliases.scss`, `src/store/themeStore.ts` and `layout/Sidebar/components/ThemeToggle.tsx`.
- `src/app/providers.tsx`: remove `initTheme`.
- Replace any remaining legacy names and hardcoded colors or sizes with tokens, until the greps pass.
- Files: the deleted files, `providers.tsx`, and any SCSS/TSX flagged by the greps.
- AC: 2, 4, 5, 6. Verify: S (all greps).

**17. Final verification**
- Run `npx tsc --noEmit`, `npm run build`, `npm run lint` (compare with the baseline), all greps, and the AC39 diff check.
- Run the full manual checklist from spec.md at 1440px and 390px.
- AC: 7, 9, 11, 35–39 (and a re-check of all M criteria). Verify: S and M.

## Baseline (filled in at step 0)
- base SHA:
- lint errors:
- color grep lines:
- undefined vars:
