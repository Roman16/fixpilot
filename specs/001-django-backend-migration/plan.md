# 001 — Plan: Django backend migration

Conventions:
- **T** = test-writer writes failing pytest tests first. **M** = manual verification only.
- Backend tests live in `backend/tests/` and use pytest-django and factory_boy. Files go to `InMemoryStorage` via a settings override.
- Contract tests: one module per resource (`tests/api/test_<resource>.py`). Each endpoint gets tests for:
  - (a) the success status code and the exact key set and types, checked against shape helpers in `tests/contract/shapes.py`, which are hand-written from the spec's API table;
  - (b) the Ukrainian error messages and status codes;
  - (c) 401 when unauthenticated;
  - (d) tenant isolation, using a two-users fixture.
- Shared fixtures go in `tests/conftest.py`: `user`, `other_user`, `auth_client` (sets the `token` cookie) and `api_client`.

## Steps

1. **Scaffold backend** (AC 1)
   - Files: `backend/manage.py`, `backend/config/{settings.py,urls.py,wsgi.py}`, `backend/apps/{accounts,crm,reports,common}/`, `backend/requirements.txt` (django, djangorestframework, psycopg, PyJWT, bcrypt, django-storages[s3], boto3, django-environ, pymongo, pytest, pytest-django, factory_boy), `backend/pytest.ini`, `backend/Dockerfile`, `docker-compose.yml` (postgres:16, minio + bucket init, backend), `backend/.env.example`.
   - Settings: `uk`, `Europe/Kyiv`, `APPEND_SLASH=False`, the password hashers from the spec, `COERCE_DECIMAL_TO_STRING=False`.
   - **T**: a smoke test that settings load and the DB is reachable.

2. **Common layer** (AC 4, 6, 13, 2)
   - Files: `apps/common/{authentication.py,exceptions.py,mixins.py,fields.py,pagination.py}`.
     - Cookie JWT auth class that returns 401 with `authenticate_header`.
     - Exception handler that produces `{"message"}`.
     - `UserScopedMixin`, which filters `get_queryset` by `request.user`.
     - A string-id field.
     - Page/limit pagination that returns `{data, pagination}`.
   - **T**: 401 cases (missing, invalid, expired, inactive), error format, pagination math.

3. **Models + migrations** (AC 2)
   - Files: `apps/accounts/models.py` (User + manager), `apps/crm/models.py` (Client, Vehicle, Employee, Order, OrderWork, OrderMaterial, Payout, ServiceTemplate, share-token generator, default templates), migrations.
   - **T**: constraints (per-user phone uniqueness, unique share_token, cascades, SET_NULL on employee/payout).

4. **Auth endpoints E1–E3** (AC 3, 5)
   - Files: `apps/accounts/{views.py,serializers.py,urls.py}`, `config/urls.py`.
   - **T**: cookie attributes, messages, blocked user 403, `last_login` updated, legacy `bcrypt$…` hash login and upgrade.

5. **Profile E4–E5 + storage** (AC 7)
   - Files: `apps/accounts/{views.py,serializers.py}`, storage settings.
   - **T**: multipart update, logo replace and remove deletes the old file, returns an absolute URL.
   - **M**: upload through the MinIO bucket.

6. **Clients + nested vehicles E6–E11, vehicle update E12** (AC 8, 6)
   - Files: `apps/crm/{serializers/clients.py,views/clients.py,views/vehicles.py,urls.py}`.
   - **T**: list shape with embedded vehicles, search, pagination, atomic create with vehicles, cascades, foreign client → 404.

7. **Share E13 + public E14** (AC 9)
   - Files: `apps/crm/views/share.py`, `apps/crm/serializers/public.py`.
   - **T**: token reuse and creation, public endpoint has no auth, totals math, status filter, no client/employee fields, bad token → 404.

8. **Employees E19–E22** (AC 11, 6)
   - Files: `apps/crm/{serializers/employees.py,views/employees.py}`.
   - **T**: payouts embedded newest first, delete clears works and keeps payouts.

9. **Orders E15–E18** (AC 10, 6)
   - Files: `apps/crm/{serializers/orders.py,views/orders.py,services/orders.py}`. Side effects live in a service function inside `transaction.atomic`, with `select_for_update` on the user row for `orderNumber`.
   - **T**: list joins, search AND `vehicleId`, all POST side effects (visitAt, mileage rule, template append and creation with defaults, per-user number), PATCH replaces works/materials, cross-tenant ids → 400.

10. **Balance E23 + payouts E24** (AC 11)
    - Files: `apps/crm/{views/payouts.py,services/payouts.py}`.
    - **T**: grouping, commission math, sort by name, rounding, archiving, `payoutId` set, no-orders 400, atomic rollback.

11. **Service templates E25–E26** (AC 12)
    - Files: `apps/crm/views/templates.py`.
    - **T**: empty default shape, upsert, malformed body 400.

12. **Admin: models + accounts** (AC 14)
    - Files: `apps/accounts/admin.py` (UserAdmin with block/unblock actions, order count), `apps/crm/admin.py` (all models, inlines, user filters).
    - **T**: staff can open changelists, non-staff are redirected, block action sets `is_active=False`, and the blocked user then gets 401/403.

13. **Admin reports** (AC 14)
    - Files: `apps/reports/{views.py,queries.py,urls.py}`, `templates/admin/reports/*.html`, admin index link.
    - **T**: the query functions return correct aggregates for a date range and user filter, CSV response headers, staff-only access.

14. **Data import command** (AC 15)
    - Files: `apps/crm/management/commands/import_mongo.py`, `apps/crm/migration/{transform.py,loader.py,files.py}`.
    - **T**: pure transforms on fixture Mongo dicts (ObjectId mapping, bcrypt prefix, orphans, materials cleanup, closedAt parsing, timestamps kept). An end-to-end run against a fake source (an in-memory iterable adapter, no real Mongo) checks `--dry-run` rollback and the non-empty-DB refusal.

15. **Verify command** (AC 16)
    - Files: `apps/crm/management/commands/verify_mongo_import.py`.
    - **T**: passes on a consistent fixture import; exits non-zero on count, sum or sample mismatch.

16. **Frontend switch** (AC 17)
    - Files:
      - `next.config.ts`: rewrites `/api/:path*` → `${BACKEND_URL}/api/:path*`.
      - `.env` / `env`: add `BACKEND_URL`.
      - `src/lib/getPublicVehicleHistory.ts`: becomes a server `fetch` to `${BACKEND_URL}/api/public/share/{token}` with `cache: 'no-store'`. The exported type stays the same and it returns null on 404.
      - `src/types/*.d.ts`: only if shapes changed, for example `IProfile.id`.
    - Services, hooks and components should not need changes.
    - **M**: `npm run lint`, `npx tsc --noEmit`. Check that multipart and `Set-Cookie` pass through the rewrite.

17. **End-to-end smoke** (AC 17)
    - **M**: run Next against Django with data imported from a dev Mongo dump and check:
      - register, log in, log out, 401 redirect;
      - profile and logo;
      - client CRUD with vehicles, vehicle edit and delete;
      - order create, edit, complete, delete, PDF;
      - employees, balance, payout;
      - template edit;
      - share link opened in a private window.

18. **Cleanup** (AC 18)
    - Delete `src/app/api/**`, `src/models/`, `src/lib/{db.ts,BaseSchema.ts,getSession.ts,shareToken.ts}`.
    - Remove the `mongoose`, `bcrypt`, `bcryptjs`, `jsonwebtoken`, `@types/jsonwebtoken` and `@vercel/blob` dependencies from `package.json`.
    - Remove `MONGODB_URI` from the env files.
    - Propose doc updates to `CLAUDE.md` (commands, architecture, backend conventions); the user must approve these edits.
    - **M**: lint and tsc, plus a grep for `mongoose|@vercel/blob|MONGODB_URI`.

19. **Cutover rehearsal** (AC 19, 15, 16)
    - **M**: on a copy of production Mongo, run the spec's cutover checklist end to end, then the rollback checklist. Record timings and the verify report. Tag `pre-django-cutover` before the real cutover.

## Order and dependencies
Step 1 → 2 → 3 → 4 come first. Steps 5–11 can run in parallel once 4 is done; 9 depends on 6 and 8, and 10 depends on 9. Steps 12–13 come after 3. Step 14 comes after 3, and 15 after 14. Step 16 comes after 4–11, then 17 → 18 → 19.
