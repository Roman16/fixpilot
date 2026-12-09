import datetime as dt

import jwt
import pytest
from django.conf import settings as django_settings
from rest_framework.test import APIClient

from tests.factories import PASSWORD, UserFactory

UNAUTH = {"message": "Неавторизовано"}


def make_token(user, *, exp=None, secret=None, **extra):
    payload = {"id": str(user.pk), "email": user.email,
               "exp": exp or (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=30))}
    payload.update(extra)
    return jwt.encode(payload, secret or django_settings.JWT_SECRET, algorithm="HS256")


def client_for(user, **kwargs):
    c = APIClient(**kwargs)
    c.cookies["token"] = make_token(user)
    return c


@pytest.fixture(autouse=True)
def _in_memory_storage(settings):
    settings.STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.InMemoryStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }


@pytest.fixture
def password():
    return PASSWORD


@pytest.fixture
def user(db):
    return UserFactory(email="owner@example.com", company_name="СТО Власник")


@pytest.fixture
def other_user(db):
    return UserFactory(email="other@example.com", company_name="СТО Чужий")


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def auth_client(user):
    return client_for(user)


@pytest.fixture
def other_client(other_user):
    return client_for(other_user)


def msg(response):
    data = response.json()
    assert isinstance(data, dict) and isinstance(data.get("message"), str), data
    return data["message"]
