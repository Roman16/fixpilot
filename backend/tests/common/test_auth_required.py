"""Plan step 2 / AC 4, 6, 13: 401 on every authenticated endpoint; error format."""
import datetime as dt
import uuid

import pytest
from rest_framework.test import APIClient

from tests.conftest import UNAUTH, client_for, make_token
from tests.factories import UserFactory

U = uuid.uuid4().hex  # any id; auth must fail before lookup

PROTECTED = [
    ("get", "/api/profile"), ("patch", "/api/profile"),
    ("get", "/api/clients"), ("post", "/api/clients"),
    ("patch", "/api/clients/1"), ("delete", "/api/clients/1"),
    ("post", "/api/clients/1/vehicles"), ("delete", "/api/clients/1/vehicles/1"),
    ("patch", "/api/vehicles/1"), ("post", "/api/vehicles/1/share"),
    ("get", "/api/orders"), ("post", "/api/orders"),
    ("patch", "/api/orders/1"), ("delete", "/api/orders/1"),
    ("get", "/api/employees"), ("post", "/api/employees"),
    ("patch", "/api/employees/1"), ("delete", "/api/employees/1"),
    ("get", "/api/employees/balance"), ("post", "/api/payouts"),
    ("get", "/api/service-templates"), ("put", "/api/service-templates"),
]


def call(client, method, path):
    return getattr(client, method)(path, data={}, format="json")


@pytest.mark.django_db
@pytest.mark.parametrize("method,path", PROTECTED)
def test_missing_cookie_is_401_with_ukrainian_message(method, path):
    r = call(APIClient(), method, path)
    assert r.status_code == 401
    assert r.json() == UNAUTH


def _bad_clients(user):
    expired = make_token(user, exp=dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=5))
    c_expired = APIClient(); c_expired.cookies["token"] = expired
    c_garbage = APIClient(); c_garbage.cookies["token"] = "not-a-jwt"
    c_secret = APIClient(); c_secret.cookies["token"] = make_token(user, secret="x" * 40)
    c_none_user = APIClient(); c_none_user.cookies["token"] = make_token(user, id="999999999")
    inactive = UserFactory(is_active=False)
    return {"expired": c_expired, "garbage": c_garbage, "wrong_secret": c_secret,
            "unknown_user": c_none_user, "inactive": client_for(inactive)}


@pytest.mark.django_db
@pytest.mark.parametrize("kind", ["expired", "garbage", "wrong_secret", "unknown_user", "inactive"])
def test_invalid_token_is_401(user, kind):
    r = _bad_clients(user)[kind].get("/api/profile")
    assert r.status_code == 401
    assert r.json() == UNAUTH


@pytest.mark.django_db
def test_401_carries_www_authenticate_header():
    r = APIClient().get("/api/profile")
    assert r.status_code == 401  # DRF would otherwise answer 403
    assert r.headers.get("WWW-Authenticate")


@pytest.mark.django_db
def test_valid_cookie_is_accepted(auth_client):
    assert auth_client.get("/api/profile").status_code == 200


@pytest.mark.django_db
def test_trailing_slash_is_not_appended(auth_client):
    assert auth_client.get("/api/profile/").status_code == 404


# --- exception handler / error format -------------------------------------------------
def _handler():
    from django.conf import settings
    from django.utils.module_loading import import_string
    return import_string(settings.REST_FRAMEWORK["EXCEPTION_HANDLER"])


def test_handler_validation_error_returns_first_message():
    from rest_framework.exceptions import ValidationError
    resp = _handler()(ValidationError({"name": ["Вкажіть ім'я."], "phone": ["Погано."]}),
                      {"view": None, "request": None})
    assert resp.status_code == 400
    assert set(resp.data) == {"message"}
    assert resp.data["message"] in ("Вкажіть ім'я.", "Погано.")


def test_handler_not_found_and_not_authenticated():
    from rest_framework.exceptions import NotAuthenticated, NotFound
    r404 = _handler()(NotFound(), {"view": None, "request": None})
    assert r404.status_code == 404 and set(r404.data) == {"message"}
    assert any("а" <= ch.lower() <= "я" or ch in "іїєґ" for ch in r404.data["message"])  # Cyrillic text
    r401 = _handler()(NotAuthenticated(), {"view": None, "request": None})
    assert r401.status_code == 401 and r401.data == UNAUTH


@pytest.mark.django_db
def test_validation_error_via_api_is_message_only(auth_client):
    r = auth_client.post("/api/employees", {"name": ""}, format="json")
    assert r.status_code == 400
    assert set(r.json()) == {"message"}
    assert isinstance(r.json()["message"], str) and r.json()["message"]
