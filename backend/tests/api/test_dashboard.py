import datetime as dt

import pytest
from django.utils import timezone

from tests.conftest import UNAUTH
from tests.factories import ClientFactory, EmployeeFactory, make_order

pytestmark = pytest.mark.django_db


def at(months_ago, day=10):
    today = timezone.localdate().replace(day=1)
    idx = today.year * 12 + today.month - 1 - months_ago
    d = dt.date(idx // 12, idx % 12 + 1, day)
    return timezone.make_aware(dt.datetime.combine(d, dt.time(12, 0)))


def test_requires_auth(api_client):
    r = api_client.get("/api/dashboard")
    assert r.status_code == 401 and r.json() == UNAUTH


def test_empty_account(auth_client):
    d = auth_client.get("/api/dashboard").json()
    assert len(d["monthly"]) == 6
    assert all(m["revenue"] == 0 and m["completed"] == 0 for m in d["monthly"])
    assert d["kpis"] == {"revenue": 0, "revenuePrev": 0, "completed": 0, "completedPrev": 0, "avgCheck": 0,
                         "inWork": 0, "clients": 0, "newClients": 0, "debt": 0, "debtOrders": 0}
    assert d["topEmployees"] == []


def test_kpis_monthly_and_top_employees(auth_client, user):
    emp = EmployeeFactory(user=user, name="Майстер")
    make_order(user, client=ClientFactory(user=user), status="completed", closed_at=at(0),
               works=[("w", 1000, emp)], materials=[("m", 100, 2)])          # 1200
    make_order(user, client=ClientFactory(user=user), status="archived", closed_at=at(0),
               works=[("w", 800, emp)])                                      # 800
    make_order(user, client=ClientFactory(user=user), status="completed", closed_at=at(1),
               works=[("w", 500, None)])
    make_order(user, client=ClientFactory(user=user), status="new", works=[("w", 9999, emp)])
    d = auth_client.get("/api/dashboard").json()
    k = d["kpis"]
    assert (k["revenue"], k["completed"], k["avgCheck"]) == (2000, 2, 1000)
    assert (k["revenuePrev"], k["completedPrev"], k["inWork"]) == (500, 1, 1)
    assert d["monthly"][-1]["revenue"] == 2000 and d["monthly"][-2]["revenue"] == 500
    assert d["statuses"] == {"new": 1, "completed": 2, "archived": 1}
    assert d["topEmployees"] == [{"id": str(emp.pk), "name": "Майстер", "amount": 1800, "works": 2}]


def test_other_users_data_never_counted(auth_client, user, other_user):
    make_order(other_user, client=ClientFactory(user=other_user), status="completed", closed_at=at(0),
               works=[("w", 777, None)])
    k = auth_client.get("/api/dashboard").json()["kpis"]
    assert k["revenue"] == 0 and k["clients"] == 0
