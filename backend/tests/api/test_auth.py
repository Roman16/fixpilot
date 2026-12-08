"""Plan step 4 / AC 3, 5: E1-E3."""
import datetime as dt

import bcrypt
import jwt
import pytest
from django.conf import settings
from django.contrib.auth.hashers import check_password
from django.utils import timezone

from tests.conftest import msg
from tests.contract.shapes import check
from tests.factories import UserFactory

pytestmark = pytest.mark.django_db
THIRTY_DAYS = 30 * 24 * 3600


def assert_auth_cookie(response, user_email):
    c = response.cookies["token"]
    assert c.value
    assert c["httponly"]
    assert c["path"] == "/"
    assert c["samesite"].lower() == "lax"
    assert int(c["max-age"]) == THIRTY_DAYS
    payload = jwt.decode(c.value, settings.JWT_SECRET, algorithms=["HS256"])
    assert set(payload) == {"id", "email", "exp"}
    assert payload["email"] == user_email
    remaining = payload["exp"] - dt.datetime.now(dt.timezone.utc).timestamp()
    assert THIRTY_DAYS - 300 < remaining <= THIRTY_DAYS + 5
    return payload


# ---- E1 login
def test_login_success(api_client, user, password):
    r = api_client.post("/api/auth/login", {"email": user.email, "password": password}, format="json")
    assert r.status_code == 200
    body = r.json()
    check(body, {"message": str, "data": {"id": str, "email": str}})
    assert body["message"] == "Logged in"
    assert body["data"] == {"id": str(user.pk), "email": user.email}
    payload = assert_auth_cookie(r, user.email)
    assert str(payload["id"]) == str(user.pk)


def test_login_updates_last_login(api_client, user, password):
    assert user.last_login is None
    before = timezone.now()
    api_client.post("/api/auth/login", {"email": user.email, "password": password}, format="json")
    user.refresh_from_db()
    assert user.last_login is not None and user.last_login >= before


def test_login_email_is_case_insensitive(api_client, user, password):
    r = api_client.post("/api/auth/login", {"email": user.email.upper(), "password": password}, format="json")
    assert r.status_code == 200


@pytest.mark.parametrize("email,pw", [("owner@example.com", "wrong"), ("nobody@example.com", "x")])
def test_login_bad_credentials(api_client, user, email, pw):
    r = api_client.post("/api/auth/login", {"email": email, "password": pw}, format="json")
    assert r.status_code == 401
    assert r.json() == {"message": "Невірний email або пароль"}
    assert "token" not in r.cookies


def test_login_blocked_user_is_403(api_client, password):
    blocked = UserFactory(is_active=False)
    r = api_client.post("/api/auth/login", {"email": blocked.email, "password": password}, format="json")
    assert r.status_code == 403
    assert r.json() == {"message": "Обліковий запис заблоковано"}
    assert "token" not in r.cookies


# ---- E2 registration
def test_registration_success(api_client):
    r = api_client.post("/api/auth/registration",
                        {"email": "New@Example.com", "password": "Passw0rd!x", "companyName": "Мото"},
                        format="json")
    assert r.status_code == 201
    body = r.json()
    check(body, {"message": str, "data": {"id": str, "email": str}})
    assert body["message"] == "User registered and logged in"
    from apps.accounts.models import User
    u = User.objects.get(email="new@example.com")  # lowercased
    assert u.company_name == "Мото" and u.check_password("Passw0rd!x")
    assert body["data"] == {"id": str(u.pk), "email": "new@example.com"}
    assert_auth_cookie(r, "new@example.com")


@pytest.mark.parametrize("email", ["owner@example.com", "OWNER@example.com"])
def test_registration_duplicate_email(api_client, user, email):
    r = api_client.post("/api/auth/registration",
                        {"email": email, "password": "Passw0rd!x", "companyName": "X"}, format="json")
    assert r.status_code == 400
    body = r.json()
    assert body["message"] == "Такий email уже зареєстровано"
    assert "error" in body


@pytest.mark.parametrize("payload", [{"password": "x" * 10, "companyName": "X"},
                                     {"email": "a@b.com", "companyName": "X"}, {}])
def test_registration_missing_fields(api_client, payload):
    r = api_client.post("/api/auth/registration", payload, format="json")
    assert r.status_code == 400
    assert isinstance(r.json()["message"], str) and r.json()["message"]
    assert "token" not in r.cookies


# ---- E3 logout
def test_logout_clears_cookie_without_auth(api_client):
    r = api_client.post("/api/auth/logout")
    assert r.status_code == 200
    assert r.json() == {"message": "Logged out"}
    c = r.cookies["token"]
    assert c.value == ""
    assert int(c["max-age"]) == 0
    assert c["path"] == "/"


# ---- AC 5 legacy bcryptjs hashes
@pytest.mark.parametrize("prefix", ["$2a$", "$2b$"])
def test_legacy_bcrypt_hash_logs_in_and_is_upgraded(api_client, prefix):
    raw = bcrypt.hashpw(b"old-password", bcrypt.gensalt(rounds=4)).decode()
    legacy = "bcrypt$" + prefix + raw[4:]
    u = UserFactory(email="legacy@example.com")
    type(u).objects.filter(pk=u.pk).update(password=legacy)

    r = api_client.post("/api/auth/login", {"email": "legacy@example.com", "password": "old-password"},
                        format="json")
    assert r.status_code == 200
    u.refresh_from_db()
    assert u.password.startswith("pbkdf2_sha256$")
    assert check_password("old-password", u.password)


def test_legacy_hash_wrong_password_rejected_and_hash_untouched(api_client):
    legacy = "bcrypt$" + bcrypt.hashpw(b"old-password", bcrypt.gensalt(rounds=4)).decode()
    u = UserFactory(email="legacy@example.com")
    type(u).objects.filter(pk=u.pk).update(password=legacy)
    r = api_client.post("/api/auth/login", {"email": "legacy@example.com", "password": "nope"}, format="json")
    assert r.status_code == 401
    u.refresh_from_db()
    assert u.password == legacy
