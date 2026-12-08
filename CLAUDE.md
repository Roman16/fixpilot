# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

Frontend (repo root):
- `npm run dev` — Next dev server (Turbopack) at http://localhost:3000
- `npm run build` / `npm start` — production build / serve
- `npm run lint` — `eslint .` (currently reports ~41 pre-existing errors, mostly `no-explicit-any`); `npx tsc --noEmit` for types. There are no frontend tests.

Backend (Django, `backend/`):
- `docker compose up -d` — Postgres 16, S3Mock (S3-compatible storage on :9000, bucket `fixpilot`) and Django on :8000 (the container runs `migrate` then gunicorn). Docker on macOS runs through Colima (`colima start`).
- Tests (need Postgres from compose): `cd backend && DATABASE_URL=postgres://fixpilot:fixpilot@localhost:5432/fixpilot .venv/bin/pytest -q`; single test: `... .venv/bin/pytest tests/api/test_orders.py::test_name`. SQLite works for a quick run but Cyrillic `icontains` and `test_database_reachable` fail there by design.
- Django admin: http://localhost:8000/admin/ (create a user with `docker compose exec backend python manage.py createsuperuser`); custom reports at `/admin/reports/`.
- Env: `backend/.env.example` (`DATABASE_URL`, `JWT_SECRET`, `AWS_*`); frontend needs `BACKEND_URL` (default `http://localhost:8000`). Never commit real secrets; `env`/`.env` at the root hold credentials and `env` is tracked in git.

## Architecture

FixPilot is a CRM for a vehicle (moto) repair shop: clients, vehicles, orders (works + materials), employees and payouts, service templates, PDF order export, and a public vehicle-history share page. UI text and API error messages are in Ukrainian.

It is a monorepo of two parts: a **Next.js (App Router, React 19) frontend** in `src/` (path alias `@/*` → `src/*`) with no server logic of its own, and a **Django REST Framework + PostgreSQL API** in `backend/`. Next rewrites `/api/:path*` to `BACKEND_URL` (`next.config.ts`), so the browser only talks to the Next origin and the auth cookie stays same-origin (no CORS). The backend replaced a former Node/Mongo implementation; the spec, plan and decisions are in `specs/001-django-backend-migration/`. Data migration from Mongo is done by the `import_mongo` / `verify_mongo_import` management commands in `apps/crm` (`mongo_id` columns keep the old ObjectIds). The production cutover and rollback steps (plan steps 18–19) are not done yet.

### Backend (`backend/`)
- Apps under `backend/apps/`: `accounts` (custom User, auth + profile), `crm` (models, serializers, `views/` per resource, `services/` for order and payout logic, Django admin, migration commands), `common` (cookie JWT auth, error handler, pagination), `reports` (admin reports). Settings in `config/settings.py`.
- Auth: HS256 JWT in an httpOnly `token` cookie (`apps/common/authentication.py`), endpoints `/api/auth/login|registration|logout`. Everything is multi-tenant: every query must be scoped to `request.user`, and ids belonging to another user are rejected. Preserve this in new views.
- API contract: JSON shapes, URLs and Ukrainian error messages are kept compatible with what the frontend services expect; ids are integers on the backend but serialized as strings. The public share endpoint is `GET /api/public/share/{token}` (unauthenticated). Contract details per endpoint live in `specs/001-django-backend-migration/spec.md`.
- Files (logos) go to S3-compatible storage via django-storages when `AWS_STORAGE_BUCKET_NAME` is set (S3Mock locally; `AWS_S3_URL_PROTOCOL` must be `http:` for it), otherwise local disk.

### Frontend
- `src/middleware.ts` only checks cookie *presence* for redirects, and its matcher covers only `/orders`, `/login`, `/registration`, `/`. Other protected pages rely on API 401s.
- Client-side 401 handling lives in the axios interceptor in `src/services/baseService.ts` (toast, logout, redirect to login). It also toasts every error, so callers shouldn't toast errors again.
- `src/services/*Service.ts` — axios wrappers extending `baseService`, one per resource; `src/hooks/<resource>/` — TanStack Query hooks (`use*List`, `use*Mutations`) wrapping them (QueryClient in `src/app/providers.tsx`). Types are ambient `.d.ts` files in `src/types`.
- `src/lib/getPublicVehicleHistory.ts` is the only server-side data fetch: it calls the Django public share endpoint for `/share/[token]`.

### Pages and UI
- Route groups: `(auth)` (login/registration), `(protected)` (app shell: Sidebar + modal container; loads `['profile']` query before rendering), plus public landing `/` and public `/share/[token]`.
- Public sharing: `POST /api/vehicles/{id}/share` generates a token; the unauthenticated `/share/[token]` page shows only completed orders.
- Modals are global: `src/store/modalStore.ts` (zustand) holds a stack; `openModal(type, props)` with `type` registered in `modalMap` in `src/app/components/modals/index.tsx`; `openConfirm(text)` returns a `Promise<boolean>`. Adding a modal requires updating both `ModalType` and `modalMap`.
- Forms: react-hook-form + zod. Shared primitives in `src/app/components/ui` (barrel `index.ts`); forms in `components/forms`, each component colocated with a SCSS module.
- Styling: SCSS modules plus global theme files in `src/styles` (light/dark via `themeStore`, `variables.scss`).
- PDF generation: `@react-pdf/renderer` in `src/utils/pdf/PdfTemplate.tsx` (Arimo font in `public/fonts` for Cyrillic).

## Task workflow

Every non-trivial task goes through `/task <description>`: clarify (ask questions) -> spec + plan in `specs/NNN-slug/` (user approves) -> failing tests -> implementation -> verify (backend pytest, `npx tsc --noEmit`, `npm run lint`). Work is delegated to subagents in `.claude/agents/` to save tokens: `explorer` (haiku, research), `planner` (opus, spec/plan), `test-writer` and `implementer` (sonnet). The main session only coordinates. Tests are written before code and must not be edited to make them pass.
