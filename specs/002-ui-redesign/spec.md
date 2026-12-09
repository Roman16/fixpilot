# 002 — UI redesign (dark graphite, mobile, accessibility)

## Goal
Give the Next.js frontend (`src/`) a new look and fix UX/accessibility problems while keeping page structure and business logic. There will be one dark graphite theme built on one set of tokens. It must work well on phones (390px) and on desktop (1440px), and it covers the app pages, the Landing (`/`) and the public `/share/[token]` page.

No API, backend, service (`src/services`), hook (`src/hooks`) or type (`src/types`) changes. No new features.

## User-visible behavior

### Theme and tokens
- One warm-neutral graphite theme, not pure black. The light theme, `themeStore`, `ThemeToggle` and `data-theme` switching are removed. Tokens live on `:root`, so the server-rendered HTML is already graphite and there is no wrong-theme flash.
- One token file, `src/styles/_tokens.scss`, holds:
  - surfaces: `--color-bg`, `--color-surface-1/2/3`
  - borders: `--color-border`, `--color-border-strong`
  - text: `--color-text-primary/secondary/muted`
  - accent: `--color-accent`, `--color-accent-hover`, `--color-on-accent`
  - status: `--color-success|warning|danger|info` plus `-bg` tints, and `--color-danger-solid`
  - `--color-overlay`
  - `--radius-sm|md|lg|pill`
  - `--space-1..10` (4, 8, 12, 16, 20, 24, 32, 40, 48, 64px)
  - `--font-size-xs|sm|base|lg|xl|2xl|3xl` (13, 14, 15, 17, 20, 24, 30px), `--line-height-*`, `--font-weight-*`
  - `--shadow-1|2|3`
  - `--focus-ring`
  - `--z-sticky|nav|dropdown|modal|toast`
  - `--touch-target: 44px`
  - `--transition-fast`
- Breakpoints are SCSS mixins in `src/styles/_breakpoints.scss`: `mobile` is < 768px, `desktop` is ≥ 768px.
- Legacy names are removed: `--color-muted`, `--color-muted-text`, `--color-main-bg`, `--color-block-bg*`, `--color-modal-bg`, `--color-field-*`, `--disabled-field-bg`, `--color-table-row-hover`, `--loader-color`, `--color-bg-hover-default-btn`, `--border-radius`, and the undefined `--text-primary`, `--text-secondary`, `--border-color`, `--bg-secondary`, `--bg-hover`, `--company-logo`.
- Base font is 15px and no text is smaller than 13px. Form controls are 16px on mobile so iOS does not zoom in. The root layout sets `<html lang="uk">`.

### Proposed palette (open decision D3). Contrast ratios are computed against `--color-bg` unless noted.
| Token | Hex | Notes |
|---|---|---|
| bg (level 0) | `#1C1B19` | app background |
| surface-1 (level 1) | `#242320` | sidebar, cards, table |
| surface-2 (level 2) | `#2D2B28` | modals, dropdowns, toasts |
| surface-3 (level 3) | `#383632` | hover, active, input fill |
| border / border-strong | `#45423D` / `#7A746B` | border-strong is 3.4:1 on surface-1 (inputs, WCAG 1.4.11) |
| text-primary | `#F2EFEA` | 15.1:1 |
| text-secondary | `#C4BFB7` | 9.5:1 |
| text-muted | `#A8A29A` | 6.8:1 on bg, 5.6:1 on surface-2, 4.8:1 on surface-3 |
| accent / hover | `#F08A4B` / `#F5A06A` | 6.9:1 on bg, 5.7:1 on surface-2 |
| on-accent (text on accent) | `#1C1B19` | 6.9:1 |
| success | `#5BC88A` | 8.3:1 |
| warning | `#E5C04A` | 9.9:1 |
| info | `#7AB0F5` | 7.7:1 |
| danger (text) / danger-solid (button bg) | `#F06A5E` / `#C8453A` | 5.7:1; white on danger-solid is 4.8:1 |

The alternative accent keeps the current violet, lightened to `#9C82E6`: 5.6:1 on bg. It needs dark text on top, because white on it is only 3.1:1.

### Layout and navigation
- **Desktop:** sidebar on surface-1. The active link gets `aria-current="page"`, an accent indicator bar and a surface-3 background. Logout is a visible `<button>` labelled "Вийти" at the bottom.
- **Mobile:** a fixed bottom nav with the 4 sections (icon + label, ≥ 44px, active state, safe-area inset), plus a compact top bar with the logo and a logout icon button. The burger menu is removed. Content is padded so the bottom nav never covers it.

### Primitives
- **Button:** variants are `default | primary | ghost | danger`, and the type matches the default value. Icon-only buttons require `aria-label` at the type level. Every button has a visible `:focus-visible` ring and is ≥ 44px tall on mobile.
- **Input / Select / Autocomplete / Textarea:**
  - tokens, an error state with `aria-invalid` and `aria-describedby`, and a label tied to its control
  - Select clear button has `aria-label="Очистити"`
  - Select trigger is keyboard-operable (Enter/Space opens, Escape closes); options are focusable
- **Pagination:** a `<nav aria-label="Пагінація">`. Prev/next have `aria-label` "Попередня сторінка" / "Наступна сторінка", and the current page has `aria-current="page"`.
- **New primitives in `ui/`:** `Skeleton`, `EmptyState` (icon, title, text, primary action), `StatusPill`, `FormError` (`role="alert"`).
- **Toasts:** styled from tokens (surface-2, text-primary, radius, shadow; success/danger icon colors).

### Modals
- **Behavior:**
  - `role="dialog"`, `aria-modal="true"`, `aria-labelledby` pointing at the header
  - Escape and overlay click close the top-most modal only
  - focus moves into the modal, is trapped while it is open, and returns to the trigger on close
  - the close button has `aria-label="Закрити"`
  - the `zIndex` prop is applied, and body scroll is locked while a modal is open
- **Mobile:** full-screen, with a sticky header and a sticky footer for actions.
- **Confirm:** `openConfirm(text, options?)` accepts `{variant?: 'primary' | 'danger', confirmText?}`; the default is `primary`. All 4 delete confirmations (order, client, vehicle, employee) use `danger`: a solid red button with initial focus on "Скасувати". Escape, overlay click and the close button all resolve `false`.

### Tables (orders, clients)
- **Desktop:** table semantics (`role="table|row|columnheader|cell"`). Expandable rows have a real `<button aria-expanded aria-controls>` expander. Row click still toggles. The search field has an accessible label.
- **Mobile:** each row becomes a card. The `Column` config gains `mobile?: 'title' | 'subtitle' | 'field' | 'hidden'`. A card shows the title and subtitle, then label: value fields, then actions in the card footer, with no horizontal scroll.
- **Loading:** the first load shows skeleton rows/cards. A refetch shows a non-blocking indicator and keeps the data visible (no full overlay).
- **Empty state:** an explanation plus a primary action ("Додати замовлення" / "Додати клієнта"). With an active search the empty state reads "Нічого не знайдено" and offers to clear the search.
- **Status:** `new` "В роботі" uses info, `completed` "Виконане" uses success, `archived` "Архів" uses neutral; each pill shows a dot and text. For `new` the pill is a `<button aria-label="Позначити замовлення №N виконаним">` with `aria-busy` while saving. Other statuses render as plain spans.

### Pages
- **Employees:**
  - consistent `Skeleton`
  - `EmptyState` with "Додати працівника"
  - the payout-history toggle is a `<button aria-expanded>`
  - icon actions are labelled
- **Clients:** vehicle items in the expanded row are keyboard-operable (link or button) and their action buttons are labelled.
- **Settings:** tabs use `role="tablist|tab"` with `aria-selected` and arrow-key navigation. `ServiceTemplatesSettingsForm` and `ProfileForm` use tokens.
- **Login / Registration:** use tokens (the `.auth-page` hardcoded colors in `global.scss` are removed).

### OrderForm
- **Sections:** grouped into "Клієнт і транспорт", "Роботи" and "Матеріали", each a `<fieldset>`/`<section>` with a heading.
- **Footer:** sticky at every width, with the total ("Разом до сплати") and the actions.
- **Validation (react-hook-form + zod):**
  - client is required: "Оберіть клієнта"
  - vehicle is required: "Оберіть транспортний засіб"
  - mileage, price and count must be ≥ 0: "Значення не може бути від'ємним"
  - errors appear inline; the first invalid field gets focus
- **"Виконано":** goes through `handleSubmit`, so it runs the same validation, and submits the current form values with `status: 'completed'`. Today it sends the unedited `order`.
- **Delete-row buttons:** always visible (no `opacity: 0`), with `aria-label="Видалити рядок N"`.
- **Mobile:** fields are stacked, each work/material row becomes a stacked card, and there is no horizontal scroll.

### Error surfacing
`OrderModal`, `ClientModal`, `EmployeeModal` and `VehiclesModal` stay open when the API call fails. They show the server message in an inline `FormError` above the footer instead of only calling `console.error`. They do not show a second toast, because the axios interceptor already toasts.

### Public pages
- **Landing:** restyled to the tokens with the same content. CTA links are styled as buttons, with no `<button>` nested inside `<a>`.
- **Share:** uses the global tokens, so its local `--bg/--surface/--text/--muted/--border/--accent` and `prefers-color-scheme` are removed. Content is unchanged. The container no longer uses `height: 100vh; overflow: hidden`, so the page scrolls naturally on phones.

## API contract
Unchanged. No routes, payloads or status codes change.

## Data model changes
None. Internal component APIs that change:
- `Button` variant typing and the icon-only `aria-label` requirement
- `Column.mobile` and new `Table` props: `emptyState`, `onClearSearch`
- `openConfirm(text, options?)` in `modalStore`
- the new primitives listed above

## Acceptance criteria
No test runner will be added. Each criterion says how it is verified: **[S]** by script, **[M]** manually in the browser at 1440px and 390px.

1. [S] Only `src/styles/_tokens.scss` defines global `--color-*`, `--space-*`, `--font-size-*`, `--radius-*`, `--z-*` and `--shadow-*` tokens. All tokens listed above exist.
2. [S] `src/styles/themes/`, `src/styles/variables.scss`, `src/store/themeStore.ts` and `ThemeToggle.tsx` are deleted. `grep -rnE "themeStore|ThemeToggle|useThemeStore|initTheme|data-theme|prefers-color-scheme" src` returns nothing.
3. [M] Hard reload (cache disabled, Slow 4G, with `localStorage.theme='light'` set) shows no light or unstyled flash on `/`, `/login`, `/orders` or `/share/[token]`.
4. [S] The undefined-variable check prints nothing, and the legacy-name grep prints nothing (commands below).
5. [S] The hardcoded-color grep prints at most 5 lines, and each of them has a `token-exempt: <reason>` comment. The Toaster in `src/app/layout.tsx` uses `var(--…)`.
6. [S] There is no numeric `font-size`, `border-radius` (except `50%`) or `z-index` outside `_tokens.scss`. No font-size is below 13px. `src/app/layout.tsx` contains `lang="uk"`.
7. [M] Spot-checked with DevTools contrast: body, muted text, pill text, primary, danger and accent button text all pass AA (≥ 4.5:1; ≥ 3:1 for input borders and the focus ring).
8. [S] `Button` variants are `default|primary|ghost|danger`. `tsc` fails if an icon-only `Button` has no `aria-label`.
9. [M] Tabbing through every page shows a visible focus ring on links, buttons, inputs, selects, nav items, row expanders, tabs and pills.
10. [S+M] The icon-only controls in Orders, Clients, Vehicles, EmployeeItem, OrderForm, Works, Materials, Pagination (prev/next) and the Select clear button all have Ukrainian `aria-label`s. Script: `tsc` plus grep of `Pagination.tsx` and `Select.tsx`.
11. [M] At 390px, every interactive target is ≥ 44×44px: buttons, nav items, expanders, pagination, select options, row delete.
12. [M] Modal: Escape and overlay click close only the top-most modal. Focus moves in, is trapped, and returns to the trigger. The close button announces "Закрити". Screen-reader/DevTools a11y tree shows a dialog with a name.
13. [M] At 390px, every modal is full-screen with sticky header and footer, and the page behind it does not scroll.
14. [S+M] `openConfirm` accepts `options.variant`. All 4 delete flows show a solid red confirm that looks different from primary, with initial focus on "Скасувати". Escape or overlay click resolves as cancel.
15. [M] Desktop sidebar: the active item is clearly marked and has `aria-current="page"`. "Вийти" is a visible `<button>`. There is no theme toggle.
16. [M] At 390px: the bottom nav shows 4 sections with an active state, the top bar shows the logo and logout, there is no burger, and the last list item is not hidden behind the nav.
17. [M] Orders and clients rows can be expanded with the keyboard (Enter/Space on the expander, `aria-expanded` toggles). Row click still works.
18. [M] At 390px, orders and clients render as cards with no horizontal scroll, and the actions are reachable.
19. [M] Orders, clients and employees show skeletons on first load. Changing page or search does not blank the list behind a full overlay.
20. [M] With no data, orders, clients and employees show an explanation and a primary action that opens the right modal. A search with no results shows "Нічого не знайдено" and a clear action.
21. [M] Status pills use distinct colors (info, success, neutral). The `new` pill is a focusable button that marks the order completed. Other pills are not interactive.
22. [M] OrderForm shows 3 headed sections. The total and actions stay visible while scrolling, at 1440px and at 390px.
23. [M] Submitting OrderForm without a client or vehicle, or with a negative mileage, price or count, shows inline Ukrainian errors and sends no request (checked in the Network tab). The first invalid field gets focus.
24. [M] "Виконано" on an invalid form sends no request. On a valid form it sends the edited values with `status: 'completed'`.
25. [S+M] `orderForm.module.scss` has no `opacity: 0` on `.delete`. Delete-row buttons are visible without hover and labelled.
26. [M] At 390px, an order can be created end-to-end (client, vehicle, a work, a material, save) without horizontal scroll or zoom.
27. [M] With the backend stopped, or with a forced 400, saving in the order, client, employee and vehicle modals keeps the modal open and shows an inline error. Exactly one toast appears.
28. [M] Toasts use the graphite surface and token colors.
29. [M] Settings tabs work with arrow keys and have the correct `aria-selected`. Profile and templates forms look correct, with no unstyled areas.
30. [M] The employee payout history toggles by keyboard, and the employee cards fit at 390px.
31. [M] Vehicle items in the clients expanded row can be opened by keyboard (they navigate to `/orders?vehicleId=…`).
32. [M] Landing uses the graphite tokens with the same text and sections, and there is no `<button>` inside `<a>` (checked in DevTools).
33. [S+M] `share.module.scss` defines no custom properties and no `prefers-color-scheme`. At 390px the share page scrolls the whole history, and orders expand.
34. [M] Login and registration use tokens and look correct at both widths.
35. [S] `npx tsc --noEmit` exits 0.
36. [S] `npm run build` exits 0.
37. [S] The `npm run lint` error count is ≤ the baseline recorded in plan step 0 (about 41). No error points at a line changed by this work.
38. [M] The manual checklist below passes for every page at 1440px and 390px.
39. [S] `git diff --name-only <base-sha> -- backend src/services src/hooks src/types` is empty.

### Verification commands
```sh
# AC4: undefined CSS variables (prints names used but never defined)
comm -23 \
  <(grep -rhoE 'var\(--[a-zA-Z0-9-]+' src | sed 's/var(//' | sort -u) \
  <(grep -rhoE '^[[:space:]]*--[a-zA-Z0-9-]+[[:space:]]*:' src | sed -E 's/^[[:space:]]*(--[a-zA-Z0-9-]+).*/\1/' | sort -u)
# AC4: legacy names
grep -rnE -- '--(color-muted|color-muted-text|color-main-bg|color-block-bg[0-9]?|color-modal-bg|color-field-[a-z-]+|disabled-field-bg|color-table-row-hover|loader-color|color-bg-hover-default-btn|border-radius|text-primary|text-secondary|border-color|bg-secondary|bg-hover|company-logo)([^a-z0-9-]|$)' src
# AC5: hardcoded colors
grep -rnE '#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(|oklch\(|oklab\(' src --include='*.scss' --include='*.tsx' --include='*.ts' \
  | grep -vE 'src/styles/_tokens.scss|src/utils/pdf/|src/app/components/Dashbord/|src/app/components/layout/Header/|token-exempt'
# AC6: literal sizes
grep -rnE '(font-size|border-radius|z-index):[[:space:]]*[0-9]' src --include='*.scss' | grep -v '_tokens.scss' | grep -v 'border-radius:[[:space:]]*50%'
```
Allowlist: `src/utils/pdf/` (PDF output) and the unreachable `Dashbord/` and `layout/Header/` are outside the scope of this redesign.

### Manual checklist (check each at 1440px and 390px)
- **Orders:** list, search, pagination, expand a row, status pill, print, edit, delete (danger confirm), empty state, skeleton.
- **Clients:** list, search, expand a row to vehicles, add, edit and delete a vehicle, share link, delete a client.
- **Employees:** cards, payout history, pay, edit, delete, empty state.
- **Settings:** both tabs, logo upload, save.
- **Order modal:** new and edit, validation, "Виконано", templates, PDF, Telegram button, error state.
- **Client modal and confirm modal:** focus, Escape, overlay, mobile full-screen.
- **Landing, share (valid token and empty history), login, registration.**
- **Global:** focus ring, 44px targets, no horizontal scroll, no flash on reload.

## Out of scope
- Backend, API, services, hooks and types.
- A light theme or theme switching.
- A new test runner.
- New pages or features.
- Dashboard (`/` inside the protected group redirects to `/orders`), the unused `layout/Header`, and the PDF template styling.
- Changing Landing copy or content.

## Risks
- **R1 (light theme):** dropping the light theme cannot be undone for users who prefer light; their saved `localStorage.theme` is ignored. A light theme could be re-added later on top of the same tokens.
- **R2 (overlay click):** overlay click now closes modals, so a half-filled OrderForm can be lost with one stray tap. See D4.
- **R3 ("Виконано"):** "Виконано" changes from "send the original order as completed" to "send the edited values as completed". This is intended, but it changes what gets saved.
- **R4 (no automated UI tests):** regressions are caught only by `tsc`, build, lint, greps and the manual checklist.
- **R5 (Sass path resolution):** shared mixins may need `sassOptions.loadPaths` in `next.config.ts` (frontend config only). This is checked in plan step 1.
- **R6 (big diff):** the diff touches almost every SCSS file. Steps are ordered so the app keeps working after each step (legacy aliases until the last step).

## Open decisions (need user confirmation)
- **D1 (light theme):** confirm dropping the light theme for good (R1).
- **D2 (Landing background):** the background image `public/img/landing_bg.webp` is commented out. The proposal is to keep it off and use a subtle radial gradient made from the tokens. The alternative is to re-enable it with a graphite overlay, which costs LCP.
- **D3 (accent):** the proposal is orange `#F08A4B` with dark text on it. The alternative is violet `#9C82E6`, which is closer to the current brand `#6748bd` (see the table).
- **D4 (overlay click on OrderForm):** close immediately as requested, or ask "Закрити без збереження?" when the form is dirty. The default is to close immediately.
- **D5 (font):** keep the system font stack (the current `'Inter'` is never loaded), or load Inter with the Cyrillic subset via `next/font/google`. Loading it adds a build-time network dependency.
- **D6 (CLAUDE.md):** the "Styling" line in `CLAUDE.md` (light/dark via `themeStore`) becomes stale. The user should update it.
