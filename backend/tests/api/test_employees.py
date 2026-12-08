"""Plan step 8 / AC 11, 6: E19-E22."""
import datetime as dt

import pytest

from tests.conftest import msg
from tests.contract.shapes import EMPLOYEE, EMPLOYEE_LIST_ITEM, check
from tests.factories import EmployeeFactory, OrderFactory, PayoutFactory, add_work

pytestmark = pytest.mark.django_db


def test_list_shape_with_payouts_newest_first(auth_client, user):
    emp = EmployeeFactory(user=user, commission_rate=12.5)
    o = OrderFactory(user=user)
    old = PayoutFactory(user=user, employee=emp, created_at=dt.datetime(2024, 1, 1, tzinfo=dt.timezone.utc))
    new = PayoutFactory(user=user, employee=emp, created_at=dt.datetime(2024, 2, 1, tzinfo=dt.timezone.utc))
    new.orders.add(o)
    r = auth_client.get("/api/employees")
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"data"}
    check(body, {"data": [EMPLOYEE_LIST_ITEM]})
    e = body["data"][0]
    assert e["commissionRate"] == 12.5
    assert [p["id"] for p in e["payouts"]] == [str(new.pk), str(old.pk)]
    assert e["payouts"][0]["orders"] == [str(o.pk)]
    assert e["payouts"][0]["employeeId"] == str(emp.pk)


def test_list_isolated(auth_client, other_user):
    EmployeeFactory(user=other_user)
    assert auth_client.get("/api/employees").json() == {"data": []}


def test_create(auth_client):
    r = auth_client.post("/api/employees", {"name": "Петро", "phone": "+380501112233", "role": "master",
                                            "commissionRate": 15}, format="json")
    assert r.status_code == 201
    check(r.json(), {"message": str, "data": EMPLOYEE})
    assert r.json()["message"] == "Працівник створений успішно"
    assert r.json()["data"]["commissionRate"] == 15


def test_create_duplicate_phone_400_but_other_tenant_ok(auth_client, user, other_user):
    EmployeeFactory(user=other_user, phone="+380501112233")
    ok = auth_client.post("/api/employees", {"name": "A", "phone": "+380501112233", "role": "r",
                                             "commissionRate": 1}, format="json")
    assert ok.status_code == 201
    dup = auth_client.post("/api/employees", {"name": "B", "phone": "+380501112233", "role": "r",
                                              "commissionRate": 1}, format="json")
    assert dup.status_code == 400 and msg(dup)


def test_patch(auth_client, user):
    e = EmployeeFactory(user=user)
    r = auth_client.patch(f"/api/employees/{e.pk}", {"name": "Нове", "phone": e.phone, "role": "boss",
                                                     "commissionRate": 20}, format="json")
    assert r.status_code == 200
    check(r.json(), EMPLOYEE)
    assert r.json()["name"] == "Нове" and r.json()["commissionRate"] == 20


def test_patch_404_foreign(auth_client, other_user):
    foreign = EmployeeFactory(user=other_user, name="Orig")
    for pk in (foreign.pk, 99999999):
        r = auth_client.patch(f"/api/employees/{pk}", {"name": "X", "phone": "1", "role": "r",
                                                       "commissionRate": 1}, format="json")
        assert r.status_code == 404
        assert r.json() == {"message": "Працівника не знайдено або оновлення не вдалося"}
    foreign.refresh_from_db()
    assert foreign.name == "Orig"


def test_delete_clears_works_and_keeps_payouts(auth_client, user):
    from apps.crm.models import Employee, OrderWork, Payout
    e = EmployeeFactory(user=user)
    p = PayoutFactory(user=user, employee=e)
    w = add_work(OrderFactory(user=user), employee=e, payout=p)
    r = auth_client.delete(f"/api/employees/{e.pk}")
    assert r.status_code == 200
    check(r.json(), {"message": str, "data": EMPLOYEE})
    assert r.json()["message"] == "Працівник успішно видалений"
    assert r.json()["data"]["id"] == str(e.pk)
    assert not Employee.objects.filter(pk=e.pk).exists()
    w.refresh_from_db()
    assert w.employee_id is None and w.payout_id == p.pk
    assert Payout.objects.filter(pk=p.pk, employee__isnull=True).exists()


def test_delete_404_foreign(auth_client, other_user):
    from apps.crm.models import Employee
    foreign = EmployeeFactory(user=other_user)
    for pk in (foreign.pk, 99999999):
        r = auth_client.delete(f"/api/employees/{pk}")
        assert r.status_code == 404 and r.json() == {"message": "Працівника не знайдено або вже видалено"}
    assert Employee.objects.filter(pk=foreign.pk).exists()
