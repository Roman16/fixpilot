"""Plan step 11 / AC 12: E25-E26."""
import pytest

from tests.conftest import client_for, msg
from tests.contract.shapes import TEMPLATE, TEMPLATE_EMPTY, check

pytestmark = pytest.mark.django_db

BODY = {"works": [{"name": "Робота", "price": 10}],
        "materials": [{"name": "Мат", "price": 5}],
        "packages": [{"name": "Пакет", "works": [{"name": "Робота", "price": 10}],
                      "materials": [{"name": "Мат", "count": 2, "price": 5}]}]}


def test_get_without_template_returns_empty_lists_exactly(auth_client):
    r = auth_client.get("/api/service-templates")
    assert r.status_code == 200
    assert r.json() == {"works": [], "materials": [], "packages": []}


def test_put_creates_then_updates_single_row(auth_client, user):
    from apps.crm.models import ServiceTemplate
    r = auth_client.put("/api/service-templates", BODY, format="json")
    assert r.status_code == 200
    check(r.json(), TEMPLATE)
    assert r.json()["works"] == BODY["works"] and r.json()["packages"] == BODY["packages"]
    first_id = r.json()["id"]
    r2 = auth_client.put("/api/service-templates", {"works": [], "materials": [], "packages": []}, format="json")
    assert r2.status_code == 200 and r2.json()["id"] == first_id and r2.json()["works"] == []
    assert ServiceTemplate.objects.filter(user=user).count() == 1
    got = auth_client.get("/api/service-templates").json()
    check(got, TEMPLATE)
    assert got["works"] == []


@pytest.mark.parametrize("bad", [
    {"works": "x", "materials": [], "packages": []},
    {"works": [123], "materials": [], "packages": []},
    {"works": [], "materials": {}, "packages": []},
    {"works": [], "materials": [], "packages": [{"name": "p", "works": "no"}]},
    [],
])
def test_put_malformed_400(auth_client, bad):
    from apps.crm.models import ServiceTemplate
    r = auth_client.put("/api/service-templates", bad, format="json")
    assert r.status_code == 400 and msg(r)
    assert not ServiceTemplate.objects.exists()


def test_templates_are_per_user(auth_client, other_client):
    auth_client.put("/api/service-templates", BODY, format="json")
    assert other_client.get("/api/service-templates").json() == {"works": [], "materials": [], "packages": []}
    other_client.put("/api/service-templates", {"works": [], "materials": [], "packages": []}, format="json")
    assert auth_client.get("/api/service-templates").json()["works"] == BODY["works"]
