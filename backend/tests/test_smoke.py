"""Plan step 1 / AC 1: settings load, DB reachable, migrations complete."""
import pytest
from django.conf import settings
from django.core.management import call_command
from django.db import connection


def test_settings_match_spec():
    assert settings.LANGUAGE_CODE == "uk"
    assert settings.TIME_ZONE == "Europe/Kyiv"
    assert settings.USE_TZ is True
    assert settings.APPEND_SLASH is False
    assert settings.AUTH_USER_MODEL == "accounts.User"
    assert settings.REST_FRAMEWORK["COERCE_DECIMAL_TO_STRING"] is False
    assert settings.JWT_SECRET


def test_password_hashers_include_pbkdf2_first_and_bcrypt():
    hashers = settings.PASSWORD_HASHERS
    assert hashers[0] == "django.contrib.auth.hashers.PBKDF2PasswordHasher"
    assert "django.contrib.auth.hashers.BCryptPasswordHasher" in hashers


def test_apps_installed():
    for app in ("apps.accounts", "apps.crm", "apps.reports", "apps.common"):
        assert any(a == app or a.startswith(app + ".") for a in settings.INSTALLED_APPS), app


@pytest.mark.django_db
def test_database_reachable():
    with connection.cursor() as cur:
        cur.execute("SELECT 1")
        assert cur.fetchone() == (1,)
    assert connection.vendor == "postgresql"


@pytest.mark.django_db
def test_no_missing_migrations():
    # raises SystemExit(1) if models and migrations are out of sync
    call_command("makemigrations", "--check", "--dry-run", verbosity=0)
