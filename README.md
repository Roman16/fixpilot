# FixPilot

CRM для мото-сервісу: клієнти, транспорт, замовлення (роботи + матеріали), оплати та борги, працівники й виплати, шаблони робіт, дашборд зі статистикою, PDF замовлення, публічна історія транспорту.

- **Frontend:** Next.js 16 (App Router, React 19) у `src/`
- **Backend:** Django 5 + DRF + PostgreSQL у `backend/`
- Деталі архітектури й команди: [CLAUDE.md](CLAUDE.md)

## Локальний запуск

```bash
docker compose up -d --build        # Postgres, S3Mock, Django :8000 (міграції запускаються самі)
npm install && npm run dev          # фронтенд на http://localhost:3000
docker compose exec backend python manage.py seed_demo   # демо-дані (опційно)
```

Фронтенд проксіює `/api/*` на `BACKEND_URL` (за замовчуванням `http://localhost:8000`).

## Перевірки

```bash
cd backend && DATABASE_URL=postgres://fixpilot:fixpilot@localhost:5432/fixpilot .venv/bin/pytest -q
npx tsc --noEmit && npm run lint     # lint: 41 відомих помилок no-explicit-any
npm run check:redesign -- --full && npm run check:filters -- --full
npm run build
```

## Реліз

1. **Секрети.** Backend з `DEBUG=false` не стартує без `SECRET_KEY` і `JWT_SECRET` (≥32 символи). Згенеруйте нові:
   `python -c "import secrets; print(secrets.token_urlsafe(60))"`. Усі змінні описані в `backend/.env.example`.
2. **HTTPS.** За замовчуванням кукі тільки по HTTPS. Задайте `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, за потреби `SECURE_SSL_REDIRECT=true` і `SECURE_HSTS_SECONDS`.
3. **База.** Контейнер backend виконує `migrate` при старті. Міграції зведені до одної `0001_initial` на застосунок: стару БД треба підготувати (замінити рядки `accounts`/`crm` у `django_migrations` на `0001_initial`), нову — створювати з нуля.
4. **Файли.** У проді задайте `BLOB_READ_WRITE_TOKEN` (Vercel Blob, публічне сховище) або `AWS_STORAGE_BUCKET_NAME` з ключами S3 (S3Mock лише для розробки). Blob має пріоритет. Без жодного з них файли йдуть на локальний диск контейнера і зникнуть при перестворенні.
5. **Фронтенд.** Збірка `npm run build`, змінна `BACKEND_URL` вказує на публічний/внутрішній адрес Django.
6. **Після деплою.** Створіть адміністратора: `python manage.py createsuperuser`; перевірте реєстрацію, логін, створення замовлення й оплату.
