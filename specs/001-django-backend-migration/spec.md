# 001 — Migrate backend to Django + PostgreSQL

## Goal
Replace the Next.js API routes + MongoDB/Mongoose with a Django REST Framework API on PostgreSQL in `backend/`, in a single cutover. The Next.js frontend keeps its current URLs, JSON shapes and UX. Add a Django admin for staff: all data, account management, reports. Move uploads from `@vercel/blob` to S3-compatible storage.

## Key decisions
- **Base URL: Next.js rewrites.** `next.config.ts` rewrites `/api/:path*` to `${BACKEND_URL}/api/:path*`. Reasons: the browser stays same-origin, so the httpOnly `token` cookie (SameSite=Lax) is set on the Next host with no CORS or cross-site cookie setup. `src/middleware.ts` cookie checks keep working. `baseService` (`baseURL: '/api'`) does not change. The server-rendered `/share/[token]` page calls Django directly at `${BACKEND_URL}`.
- **IDs:** Postgres `BigAutoField` PKs. The API returns every id (including FK ids such as `clientId` and `employeeId`) as a **string**, so the TS types (`id: string`) keep working. Input accepts strings or ints. Every migrated table has a nullable unique `mongo_id CHAR(24)` for traceability and verification.
- **Auth:** a custom DRF authentication class reads the `token` cookie and verifies a PyJWT HS256 token with payload `{id, email, exp}`, valid for 30 days. If the cookie is missing or invalid, or the user is inactive, the API returns 401 `{"message": "Неавторизовано"}` (not DRF's 403). Cookie attributes stay the same: httpOnly, `path=/`, `SameSite=Lax`, `Secure` controlled by env, `maxAge` 30 days. `JWT_SECRET` is rotated at cutover, so all users log in again once.
- **Passwords:** a custom user model (`accounts.User`, `USERNAME_FIELD="email"`). Imported bcryptjs hashes (`$2a$/$2b$…`) are stored as `bcrypt$<hash>`. `PASSWORD_HASHERS` contains `PBKDF2PasswordHasher` (default) and `BCryptPasswordHasher`. Django verifies the legacy hashes and re-hashes them to PBKDF2 on successful login.
- **Error format:** a global DRF exception handler always returns `{"message": "<Ukrainian text>"}`. Validation errors become 400 with the first field error in Ukrainian. `LANGUAGE_CODE="uk"`, `TIME_ZONE="Europe/Kyiv"`, `USE_TZ=True`.
- **Money:** `DecimalField(12,2)`, serialized as JSON numbers (`COERCE_DECIMAL_TO_STRING=False`).
- **URLs:** no trailing slashes (`APPEND_SLASH=False`), so the paths match the current ones exactly.
- **Tenancy:** every authenticated view filters by `user=request.user` through a shared mixin. Objects belonging to another user return 404, never 403. Every FK id in a request body (client, vehicle, employee) is checked to belong to `request.user`.

## Data model (PostgreSQL)
All models have `created_at` and `updated_at`. Importing preserves the Mongo timestamps, so they use `default=timezone.now` instead of `auto_now_add`.

| Model | Fields | Notes |
|---|---|---|
| `accounts.User` (AbstractUser, no username) | email (unique, ci), password, company_name, phone, address, logo (FileField, S3), is_active, is_staff, last_login, date_joined | `is_active=False` means blocked |
| `crm.Client` | user FK, name, phone, comment, visit_at (null) | unique (user, phone) when phone != '' |
| `crm.Vehicle` | user FK, client FK CASCADE, brand, model, year (char), mileage (int null), plate, vin, share_token (char 32, unique, null; generated on create) | |
| `crm.Employee` | user FK, name, phone, role, commission_rate Decimal(5,2) null | unique (user, phone) when phone != '' |
| `crm.Order` | user FK, client FK CASCADE null, vehicle FK CASCADE null, mileage, order_number int, status (`new`/`completed`/`archived`), closed_at datetime null | index (user, created_at) |
| `crm.OrderWork` | order FK CASCADE, position, name, price, employee FK SET_NULL null, payout FK SET_NULL null | replaces embedded `works` |
| `crm.OrderMaterial` | order FK CASCADE, position, name, price, count (Decimal, default 1) | replaces untyped `materials` |
| `crm.Payout` | user FK, employee FK SET_NULL null, total_amount, total_commission, commission (rate), orders M2M Order | history is kept when the employee is deleted |
| `crm.ServiceTemplate` | user OneToOne, works JSON, materials JSON, packages JSON | the defaults from `ServiceTemplate.ts` are ported verbatim |

## API contract
Prefix `/api`. JSON keys stay camelCase. "Auth" means the endpoint returns 401 `Неавторизовано` without a valid cookie. Shared shapes:
- **Client** `{id, name, phone, comment, visitAt, createdAt, updatedAt}`
- **Vehicle** `{id, userId, clientId, brand, model, year, mileage, plate, vin, shareToken, createdAt, updatedAt}`
- **Order** `{id, userId, clientId, vehicleId, mileage, orderNumber, status, works:[{name, price, employeeId, payoutId}], materials:[{name, price, count}], closedAt, createdAt, updatedAt}`
- **Pagination** `{total, page, limit, pages}`

| # | Method & path | Auth | Request | Success | Errors |
|---|---|---|---|---|---|
| E1 | POST `/auth/login` | no | `{email, password}` | 200 `{message:"Logged in", data:{id,email}}` + sets cookie; updates `last_login` | 401 `Невірний email або пароль`; 403 `Обліковий запис заблоковано` (inactive) |
| E2 | POST `/auth/registration` | no | `{email, password, companyName}` | 201 `{message:"User registered and logged in", data:{id,email}}` + sets cookie | 400 `{message, error}` = `Такий email уже зареєстровано`; 400 if email/password are missing |
| E3 | POST `/auth/logout` | no | – | 200 `{message:"Logged out"}`, cookie cleared (maxAge 0) | – |
| E4 | GET `/profile` | yes | – | 200 `{id, companyName, email, phone, address, logo}` (strings, `''` when empty; logo is an absolute URL) | 404 |
| E5 | PATCH `/profile` | yes | multipart: `companyName?, email?, phone?, address?, logo? (file), removeLogo?='true'` | 200 same shape as E4; a replaced or removed logo is deleted from storage | 400 email taken / invalid image |
| E6 | GET `/clients?page=1&limit=20&search=` | yes | – | 200 `{data:[Client + vehicles:[{id,brand,model,plate,year,vin,mileage}]], pagination}`, newest first; search is icontains on name/phone | – |
| E7 | POST `/clients` | yes | `{name, phone, comment, vehicles?:[…]}` | 201 `{message:"Клієнт створений успішно", data: Client + vehicles:[Vehicle]}`; vehicles are created only if `vehicles[0].brand` is set; atomic | 400 duplicate phone |
| E8 | PATCH `/clients/{id}` | yes | `{name, phone, comment}` | 200 Client | 404 `Клієнта не знайдено або оновлення не вдалося` |
| E9 | DELETE `/clients/{id}` | yes | – | 200 `{message:"Клієнт успішно видалений"}`; cascades to vehicles and orders | 404 `Клієнта не знайдено або вже видалено` |
| E10 | POST `/clients/{id}/vehicles` | yes | `{brand, model, year, mileage, plate, vin}` | 201 `{message:"Транспортний засіб створений успішно", data: Vehicle}` | 404 if the client is not owned |
| E11 | DELETE `/clients/{id}/vehicles/{vehicleId}` | yes | – | 200 `{message:"ТЗ успішно видалений"}`; cascades to the vehicle's orders | 404 `ТЗ не знайдено або вже видалено` |
| E12 | PATCH `/vehicles/{id}` | yes | `{brand, model, year, mileage, plate, vin}` | 200 Vehicle | 404 `ТЗ не знайдено або оновлення не вдалося` |
| E13 | POST `/vehicles/{id}/share` | yes | – | 200 `{token}`; creates the token if it is missing | 404 `ТЗ не знайдено` |
| E14 | GET `/public/share/{token}` | **no** | – | 200 `PublicVehicleHistory` (the shape in `src/lib/getPublicVehicleHistory.ts`): only `completed`/`archived` orders, newest first; no client or employee data | 404 `Не знайдено` (also for tokens that are not 32 hex characters) |
| E15 | GET `/orders?page&limit&search&vehicleId` | yes | – | 200 `{data:[Order + client:Client + vehicle:Vehicle], pagination}`; only orders with an existing client and vehicle; newest first; search is icontains on client name/phone and vehicle brand/model/plate; `vehicleId` is **AND**ed with search | – |
| E16 | POST `/orders` | yes | `{clientId, vehicleId, mileage, works, materials}` | 201 `{message:"Замовлення створено успішно", data: Order + client + vehicle}`. Side effects, all in one transaction: status `new`; `orderNumber` = per-user max + 1; client `visitAt=now`; vehicle mileage is raised if the new value is null or higher; new work names (trimmed, deduplicated) are appended to the ServiceTemplate (created with defaults if missing) | 400 if client/vehicle/employee is not owned |
| E17 | PATCH `/orders/{id}` | yes | `{status, mileage, works, materials, closedAt}` | 200 Order; works and materials are replaced as a whole | 404 `Замовлення не знайдено або оновлення не вдалося` |
| E18 | DELETE `/orders/{id}` | yes | – | 200 `{message:"Замовлення успішно видалене"}` | 404 `Замовлення не знайдено або вже видалено` |
| E19 | GET `/employees` | yes | – | 200 `{data:[{id,name,phone,role,commissionRate,createdAt,updatedAt, payouts:[{id,employeeId,totalAmount,totalCommission,commission,orders:[id],createdAt}] newest first}]}` | – |
| E20 | POST `/employees` | yes | `{name, phone, role, commissionRate}` | 201 `{message:"Працівник створений успішно", data: Employee}` | 400 duplicate phone |
| E21 | PATCH `/employees/{id}` | yes | same as E20 | 200 Employee | 404 `Працівника не знайдено або оновлення не вдалося` |
| E22 | DELETE `/employees/{id}` | yes | – | 200 `{message:"Працівник успішно видалений", data: Employee}`; the employee is cleared from works | 404 `Працівника не знайдено або вже видалено` |
| E23 | GET `/employees/balance` | yes | – | 200 `[{id, employee:{id,name,commissionRate}, totalAmount, totalCommission, works:[{orderId, work, price, commission, vehicle:{id,brand,model,plate}}]}]` built from unpaid works of `completed` orders; sorted by employee name. `_id` keys become `id` (the frontend does not read `_id`) | – |
| E24 | POST `/payouts` | yes | – | 201 `{payouts:[Payout]}`: one payout per employee with works on `completed` orders; `totalCommission = round(totalAmount * rate/100)`; the works get `payout` set; all those orders become `archived`; atomic | 400 `Немає замовлень для виплати` |
| E25 | GET `/service-templates` | yes | – | 200 `{id, works, materials, packages, createdAt, updatedAt}`, or `{works:[],materials:[],packages:[]}` if there is no template | – |
| E26 | PUT `/service-templates` | yes | `{works, materials, packages}` | 200 the template (upsert) | 400 malformed body |

Unexpected errors return 500 with the endpoint's current Ukrainian message (for example `Сталась помилка при створенні замовлення`).

## Django admin (`/admin/`, staff only, Ukrainian UI)
- All models are registered with search and filters, and every model has a user filter. `Order` shows works and materials inline. `Client` shows vehicles inline. Staff can view and edit data for all users.
- User admin: list showing email, company, is_active, last_login, date_joined, order count. Actions "Заблокувати" and "Розблокувати" (toggle `is_active`). Staff set a new password with the built-in admin password form; there is no email infrastructure.
- A "Звіти" admin view with a date range and an optional user filter. Orders: count and revenue (works + materials) by status, per user and per month. Payouts: totals per user and per employee. Activity: new registrations, last login, last order date per user. Each report has CSV export.

## Files / storage
`django-storages` (S3 backend) with settings from env (`AWS_S3_ENDPOINT_URL`, bucket, keys, `AWS_S3_CUSTOM_DOMAIN`). Logos are stored at `logos/{userId}/{timestamp}-{safeName}`, are public-read, and the API returns absolute URLs. Dev uses MinIO in Docker Compose.

## Acceptance criteria
1. `docker compose up` starts Postgres, MinIO and Django. `pytest` runs green inside `backend/`. `python manage.py migrate` applies all migrations cleanly.
2. All models in the table exist with the listed constraints. All ids in API responses are strings.
3. E1–E3 behave as specified, including the cookie attributes, the Ukrainian messages and the 403 for blocked users.
4. Any authenticated endpoint returns 401 `{"message":"Неавторизовано"}` when the cookie is missing, invalid or expired, or the user is inactive.
5. A user imported with a bcryptjs hash can log in with their old password, and the hash is then upgraded to PBKDF2.
6. Every authenticated endpoint is tenant-isolated: user B gets 404 or an empty list for user A's objects, and cannot reference A's client/vehicle/employee ids in request bodies.
7. E4–E5 work with multipart, store logos in S3 storage and delete replaced or removed logos.
8. E6–E12 return the shapes, pagination, search, cascades and messages specified.
9. E13–E14: share tokens are generated and reused, and the public endpoint works without auth and exposes no client or employee data.
10. E15–E18, including all POST side effects and per-user `orderNumber`.
11. E19–E24, including the balance math, payout rounding, archiving and atomicity.
12. E25–E26, including default templates when one is created through E16.
13. Errors always use the `{"message": …}` format, with Ukrainian text.
14. Admin: staff can view and edit all data of all users, block and unblock users, and set passwords. The reports view shows order, payout and activity stats for a date range and exports CSV. Non-staff users cannot access `/admin/`.
15. `manage.py import_mongo` imports all collections into an empty database in one transaction. It maps ObjectIds through `mongo_id`, keeps timestamps, `orderNumber` and share tokens, copies logos from Vercel Blob to S3 (`--skip-files` keeps the old URLs), and writes a report of skipped or orphaned records. `--dry-run` rolls back.
16. `manage.py verify_mongo_import` compares row counts per collection and per user, money sums per user (works, materials, payouts), share tokens and order numbers, and deep-compares N random documents per collection. It exits non-zero on any mismatch.
17. The frontend runs unchanged through the rewrite: login, registration, logout, profile with logo, clients, vehicles, orders, PDF, employees, balance, payouts, templates and `/share/[token]` all pass the manual smoke checklist (plan step 17). `npm run lint` and `npx tsc --noEmit` pass.
18. After cleanup the repo has no `src/app/api`, Mongoose models, Mongo/JWT/bcrypt/`@vercel/blob` dependencies or `MONGODB_URI` usage.
19. The cutover and rollback checklists below have been rehearsed once on a copy of production data.

## Data migration (ObjectId → id)
- Source: `pymongo` reading `MONGODB_URI` (read-only). The transform functions are pure (Mongo dict → model kwargs) so they can be unit-tested on fixture dicts.
- Import order: users → clients → vehicles → employees → orders (+works, materials) → payouts (+M2M) → service templates. An in-memory map `{collection: {oid_hex: pk}}` resolves FKs, and every row also stores `mongo_id`.
- Rules: emails are lowercased. A duplicate email aborts the import. Vehicles whose client is missing are skipped and reported (their share links stop working). Orders with a missing client or vehicle are imported with null FKs and reported. Works with an unknown employee get null. Materials keep only `name/price/count`, and unknown keys are reported. Unparseable `closedAt` becomes null and is reported. `commissionRate` null stays null. A missing `shareToken` stays null (it is generated on the first share).

## Cutover checklist
1. Freeze: announce downtime and put the old app in maintenance (stop or block writes).
2. Take a Mongo backup (`mongodump`) and keep it.
3. Run `migrate`, then `import_mongo`, then `verify_mongo_import` against the production Postgres. Stop if verify fails.
4. Spot-check in admin: the 3 largest accounts, and one login with a known test account.
5. Deploy the frontend build without `src/app/api`, with `BACKEND_URL` set and a new `JWT_SECRET`.
6. Run the smoke checklist on production, then lift maintenance.

## Rollback checklist
1. Redeploy the previous frontend (git tag `pre-django-cutover`) with the old env (`MONGODB_URI`, old `JWT_SECRET`, Blob token).
2. Mongo was never written to, so it is still consistent with the pre-cutover state.
3. Writes made in Postgres after cutover are lost on rollback. Export them with `dumpdata` filtered by `created_at > cutover` for manual re-entry. Rollback is only allowed within the first 48 hours. Old Blob files are kept for 30 days.

## Out of scope
Production deployment and hosting of Django, Postgres and S3 · frontend test runner · new features or UI changes · email/password-reset flows for end users · strangler/dual-run.

## Open risks / assumptions
- **Behavior changes, assumed acceptable** (each fixes a tenancy bug or a quirk):
  - `orderNumber` becomes per-user. Today it is global and unscoped.
  - Client/employee phone uniqueness becomes per-user. Today it is global across tenants.
  - Deleting a client also deletes its vehicles. Today they are orphaned.
  - `vehicleId` is ANDed with search. Today it is ORed.
  - Payouts now set `payoutId` on works.
  - Cross-tenant FK ids are rejected.
- Everyone has to log in again after cutover because `JWT_SECRET` is rotated and ids change.
- CSRF: cookie auth relies on SameSite=Lax, the same as today. No CSRF tokens are added.
- `getPublicVehicleHistory` becomes an HTTP call from the Next server to Django. Share pages depend on `BACKEND_URL` being reachable server-side.
- The Next rewrite proxy has to pass multipart logo uploads and `Set-Cookie` through intact. Verify early (plan step 5/16).
- Logos are public-read in S3. The brief mentions "photos", but only `User.logo` uploads exist in the code. Assumes there are no other Blob files.
- Floats in Mongo money fields are rounded to 2 decimals. Verify compares sums with a 0.01 tolerance per row.
- Superusers are also `User` rows and could log into the app. Acceptable.
