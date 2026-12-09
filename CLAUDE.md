# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

Frontend (repo root):
- `npm run dev` — Next dev server (Turbopack) at http://localhost:3000
- `npm run build` / `npm start` — production build / serve
- `npm run lint` — `eslint .` (currently reports ~41 pre-existing errors, mostly `no-explicit-any`); `npx tsc --noEmit` for types. There are no frontend tests; acceptance is scripted instead: `npm run check:redesign` and `npm run check:filters` (static greps; add `-- --full` to also run tsc, build and the eslint baseline of 41 errors). `check:redesign` skips AC39 unless `BASE_SHA=<sha>` is set.

Backend (Django, `backend/`):
- `docker compose up -d` — Postgres 16, S3Mock (S3-compatible storage on :9000, bucket `fixpilot`) and Django on :8000 (the container runs `migrate` then gunicorn). Docker on macOS runs through Colima (`colima start`).
- Tests (need Postgres from compose): `cd backend && DATABASE_URL=postgres://fixpilot:fixpilot@localhost:5432/fixpilot .venv/bin/pytest -q`; single test: `... .venv/bin/pytest tests/api/test_orders.py::test_name`. SQLite works for a quick run but Cyrillic `icontains` and `test_database_reachable` fail there by design.
- Django admin: http://localhost:8000/admin/ (create a user with `docker compose exec backend python manage.py createsuperuser`); custom reports at `/admin/reports/`.
- Demo data: `docker compose exec backend python manage.py seed_demo` (clients, vehicles, orders, employees for a demo account).
- Env: `backend/.env.example` (`DATABASE_URL`, `JWT_SECRET`, `AWS_*`); frontend needs `BACKEND_URL` (default `http://localhost:8000`). Never commit real secrets; the root `env` and `.env*` files are git-ignored.
- Migrations are a single squashed `0001_initial` per app. A database created from older migrations must get its `django_migrations` rows for `accounts`/`crm` replaced by `0001_initial`.

## Architecture

FixPilot is a CRM for a vehicle (moto) repair shop: clients, vehicles, orders (works + materials) with payments and debts, employees and payouts, service templates, a statistics dashboard, PDF order export, and a public vehicle-history share page. UI text and API error messages are in Ukrainian.

It is a monorepo of two parts: a **Next.js (App Router, React 19) frontend** in `src/` (path alias `@/*` → `src/*`) with no server logic of its own, and a **Django REST Framework + PostgreSQL API** in `backend/`. Next rewrites `/api/:path*` to `BACKEND_URL` (`next.config.ts`), so the browser only talks to the Next origin and the auth cookie stays same-origin (no CORS). The spec, plan and decisions for the backend are in `specs/001-django-backend-migration/`.

### Backend (`backend/`)
- Apps under `backend/apps/`: `accounts` (custom User, auth + profile), `crm` (models, serializers, `views/` per resource, `services/` for order, payout, payment and dashboard logic, `filters.py` for list-filter parsing, Django admin, the `seed_demo` command), `common` (cookie JWT auth, error handler, pagination), `reports` (admin reports). Settings in `config/settings.py`.
- Auth: HS256 JWT in an httpOnly `token` cookie (`apps/common/authentication.py`), endpoints `/api/auth/login|registration|logout`. Everything is multi-tenant: every query must be scoped to `request.user`, and ids belonging to another user are rejected. Preserve this in new views.
- Lists accept filters as query params. Orders: `status` (comma list), `dateFrom`/`dateTo` (whole days, Europe/Kyiv), `employeeId`, `payment` (`unpaid|partial|paid`). Clients: `visitFrom`/`visitTo`, `noVisitDays`, `inProgress`, `hasDebt`. Invalid values return 400 with a Ukrainian message (parsers in `apps/crm/filters.py`).
- Money: an order total is works + materials (`price * count`). Payments are rows in `crm.Payment` (partial payments allowed, overpaying is rejected); `paymentStatus` is derived. Debt = unpaid part of *completed/archived* orders only. Order responses carry `total`, `paid`, `paymentStatus`, `payments`; `POST /api/orders/{id}/payments`, `DELETE .../payments/{pid}`, `POST /api/orders/{id}/duplicate`; `GET /api/dashboard` returns KPIs, 6-month revenue, top employees, debtors.
- API contract: JSON shapes, URLs and Ukrainian error messages are kept compatible with what the frontend services expect; ids are integers on the backend but serialized as strings. The public share endpoint is `GET /api/public/share/{token}` (unauthenticated). Contract details per endpoint live in `specs/001-django-backend-migration/spec.md`.
- Files (logos): Vercel Blob when `BLOB_READ_WRITE_TOKEN` is set (`apps/common/blob_storage.py`, plain-HTTP REST client, public store), else S3-compatible storage via django-storages when `AWS_STORAGE_BUCKET_NAME` is set (S3Mock locally; `AWS_S3_URL_PROTOCOL` must be `http:` for it), otherwise local disk. Legacy logo URLs imported from Mongo are stored as full URLs and returned as is.

### Frontend
- `src/middleware.ts` only checks cookie *presence* for redirects, and its matcher covers only `/orders`, `/dashboard`, `/login`, `/registration`, `/`. Other protected pages rely on API 401s.
- Client-side 401 handling lives in the axios interceptor in `src/services/baseService.ts` (toast, logout, redirect to login). It also toasts every error, so callers shouldn't toast errors again.
- `src/services/*Service.ts` — axios wrappers extending `baseService`, one per resource; `src/hooks/<resource>/` — TanStack Query hooks (`use*List`, `use*Mutations`) wrapping them (QueryClient in `src/app/providers.tsx`). Types are `.d.ts` files in `src/types` (imported by path, e.g. `@/types/order`).
- `src/lib/getPublicVehicleHistory.ts` is the only server-side data fetch: it calls the Django public share endpoint for `/share/[token]`.

### Pages and UI
- Sidebar order: Статистика (`/dashboard`), Замовлення, Клієнти, Працівники, Налаштування. The mobile bottom nav shows the same five items (settings is labelled «Опції» there).
- Route groups: `(auth)` (login/registration), `(protected)` (app shell: Sidebar + modal container; loads `['profile']` query before rendering), plus public landing `/` and public `/share/[token]`.
- Public sharing: `POST /api/vehicles/{id}/share` generates a token; the unauthenticated `/share/[token]` page shows only completed orders.
- Modals are global: `src/store/modalStore.ts` (zustand) holds a stack; `openModal(type, props)` with `type` registered in `modalMap` in `src/app/components/modals/index.tsx`; `openConfirm(text)` returns a `Promise<boolean>`. Adding a modal requires updating both `ModalType` and `modalMap`.
- Forms: react-hook-form + zod. Shared primitives in `src/app/components/ui` (barrel `index.ts`); forms in `components/forms`, each component colocated with a SCSS module.
- Styling: one dark graphite theme, no theme switcher. Design tokens (CSS custom properties) in `src/styles/_tokens.scss`, `mobile` (<768px) / `desktop` (>=768px) mixins in `_breakpoints.scss`, globals in `global.scss`. Use tokens, not literal colors/sizes; mobile touch targets are 44px and form inputs 16px. Primitives in `ui/` include `Table` (mobile cards, internal scroll on desktop, `toolbar` and `isFiltered` slots), `StatusPill`, `EmptyState`, `Skeleton`, `FormError`.
- Filters: `src/app/components/filters/` (`FilterBar`, `FilterGroup`, `ToggleChip`, `DateRange`, `FilterPanel`). Desktop shows controls inline under the search with all labels above their controls; mobile shows a «Фільтри» button with a count badge and a sheet. Filter state lives in the page component only (no URL sync); any change resets to page 1.
- Orders table: payment pill column (opens `paymentModal`), duplicate button (creates a copy and opens it in `orderModal`). Clients table: debt column and «З боргом» filter.
- PDF generation: `@react-pdf/renderer` in `src/utils/pdf/PdfTemplate.tsx` (Arimo font in `public/fonts` for Cyrillic).

## Task workflow

Every non-trivial task goes through `/task <description>`: clarify (ask questions) -> spec + plan in `specs/NNN-slug/` (user approves) -> failing tests -> implementation -> verify (backend pytest, `npx tsc --noEmit`, `npm run lint`). Work is delegated to subagents in `.claude/agents/` to save tokens: `explorer` (haiku, research), `planner` (opus, spec/plan), `test-writer` and `implementer` (sonnet). The main session only coordinates. Tests are written before code and must not be edited to make them pass.
