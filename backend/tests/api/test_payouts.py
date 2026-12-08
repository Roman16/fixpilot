"""Plan step 10 / AC 11: E23-E24."""
import datetime as dt

import pytest
from rest_framework.test import APIClient

from tests.conftest import UNAUTH, make_token, msg
from tests.contract.shapes import BALANCE_ITEM, PAYOUT, check
from tests.factories import EmployeeFactory, OrderFactory, make_order

pytestmark = pytest.mark.django_db


@pytest.fixture
def emps(user):
    return (EmployeeFactory(user=user, name="Богдан", commission_rate=15),
            EmployeeFactory(user=user, name="Андрій", commission_rate=10))


# ---------------- E23 balance
def test_balance_grouping_math_and_sorting(auth_client, user, emps):
    bogdan, andriy = emps
    o1 = make_order(user, status="completed", works=[("Масло", 1000, andriy), ("Фільтр", 500, bogdan)])
    o2 = make_order(user, status="completed", works=[("Гальма", 2000, andriy)])
    r = auth_client.get("/api/employees/balance")
    assert r.status_code == 200
    body = r.json()
    check(body, [BALANCE_ITEM])
    assert [b["employee"]["name"] for b in body] == ["Андрій", "Богдан"]  # sorted by name
    a, b = body
    assert a["id"] == str(andriy.pk) and a["employee"] == {"id": str(andriy.pk), "name": "Андрій",
                                                           "commissionRate": 10}
    assert a["totalAmount"] == 3000 and a["totalCommission"] == 300
    assert {w["orderId"] for w in a["works"]} == {str(o1.pk), str(o2.pk)}
    w = next(w for w in a["works"] if w["work"] == "Масло")
    assert w["price"] == 1000 and w["commission"] == 100
    assert w["vehicle"] == {"id": str(o1.vehicle.pk), "brand": o1.vehicle.brand, "model": o1.vehicle.model,
                            "plate": o1.vehicle.plate}
    assert b["totalAmount"] == 500 and b["totalCommission"] == 75


def test_balance_only_unpaid_completed_works_with_employee(auth_client, user, emps):
    from apps.crm.models import Payout
    _, andriy = emps
    make_order(user, status="new", works=[("new", 100, andriy)])
    make_order(user, status="archived", works=[("arch", 100, andriy)])
    make_order(user, status="completed", works=[("nobody", 100, None)])
    paid = Payout.objects.create(user=user, employee=andriy, total_amount=1, total_commission=1, commission=10)
    o = make_order(user, status="completed", works=[("ok", 700, andriy)])
    from tests.factories import add_work
    add_work(o, "paid", 300, andriy, payout=paid)
    body = auth_client.get("/api/employees/balance").json()
    assert len(body) == 1 and [w["work"] for w in body[0]["works"]] == ["ok"] and body[0]["totalAmount"] == 700


def test_balance_empty_and_isolated(auth_client, other_user):
    e = EmployeeFactory(user=other_user)
    make_order(other_user, status="completed", works=[("x", 100, e)])
    assert auth_client.get("/api/employees/balance").json() == []


# ---------------- E24 payouts
def test_payout_creates_one_per_employee_and_archives(auth_client, user, emps):
    from apps.crm.models import Order, OrderWork, Payout
    bogdan, andriy = emps
    o1 = make_order(user, status="completed", works=[("a", 333, andriy), ("b", 339, bogdan)])
    o2 = make_order(user, status="completed", works=[("c", 335, bogdan)])
    untouched_new = make_order(user, status="new", works=[("d", 100, andriy)])
    r = auth_client.post("/api/payouts")
    assert r.status_code == 201
    body = r.json()
    check(body, {"payouts": [PAYOUT]})
    assert len(body["payouts"]) == 2
    by_emp = {p["employeeId"]: p for p in body["payouts"]}
    pa, pb = by_emp[str(andriy.pk)], by_emp[str(bogdan.pk)]
    assert (pa["totalAmount"], pa["commission"], pa["totalCommission"]) == (333, 10, 33)  # 33.3 -> 33
    assert (pb["totalAmount"], pb["commission"], pb["totalCommission"]) == (674, 15, 101)  # 101.1 -> 101
    assert pa["orders"] == [str(o1.pk)] and set(pb["orders"]) == {str(o1.pk), str(o2.pk)}
    assert Payout.objects.count() == 2
    for o in (o1, o2):
        o.refresh_from_db()
        assert o.status == "archived"
    untouched_new.refresh_from_db()
    assert untouched_new.status == "new"
    paid = OrderWork.objects.filter(order__in=[o1, o2])
    assert all(w.payout_id is not None for w in paid)
    assert OrderWork.objects.get(name="a").payout_id == int(pa["id"])
    assert OrderWork.objects.get(name="d").payout_id is None
    # balance now empty, payouts show on the employee
    assert auth_client.get("/api/employees/balance").json() == []


def test_payout_rounding_up(auth_client, user):
    e = EmployeeFactory(user=user, commission_rate=15)
    make_order(user, status="completed", works=[("x", 339, e)])
    assert auth_client.post("/api/payouts").json()["payouts"][0]["totalCommission"] == 51  # 50.85 -> 51


def test_payout_no_orders_400(auth_client, user, emps):
    make_order(user, status="new", works=[("n", 1, emps[0])])
    make_order(user, status="completed", works=[("no employee", 1, None)])
    r = auth_client.post("/api/payouts")
    assert r.status_code == 400 and r.json() == {"message": "Немає замовлень для виплати"}


def test_payout_ignores_other_tenants(auth_client, other_client, user, other_user, emps):
    from apps.crm.models import Order, Payout
    foreign_emp = EmployeeFactory(user=other_user)
    fo = make_order(other_user, status="completed", works=[("f", 500, foreign_emp)])
    make_order(user, status="completed", works=[("m", 100, emps[1])])
    r = auth_client.post("/api/payouts")
    assert r.status_code == 201 and len(r.json()["payouts"]) == 1
    fo.refresh_from_db()
    assert fo.status == "completed"
    assert not Payout.objects.filter(user=other_user).exists()


def test_payout_is_atomic(user, emps, monkeypatch):
    from django.db.models import QuerySet
    from apps.crm.models import Order, OrderWork, Payout
    from tests.conftest import client_for
    bogdan, andriy = emps
    o = make_order(user, status="completed", works=[("a", 100, andriy), ("b", 100, bogdan)])

    def boom(*a, **k):
        raise RuntimeError("boom")

    # Archiving orders is the last step: make it fail whichever way it is done.
    real_update = QuerySet.update

    def guarded_update(self, **kw):
        if self.model is Order:
            boom()
        return real_update(self, **kw)

    monkeypatch.setattr(QuerySet, "update", guarded_update)
    monkeypatch.setattr(QuerySet, "bulk_update", lambda self, *a, **k: boom() if self.model is Order else None)
    monkeypatch.setattr(Order, "save", boom)
    c = client_for(user, raise_request_exception=False)
    r = c.post("/api/payouts")
    assert r.status_code == 500
    assert isinstance(r.json().get("message"), str)
    assert Payout.objects.count() == 0
    assert OrderWork.objects.filter(payout__isnull=False).count() == 0
    monkeypatch.undo()
    o.refresh_from_db()
    assert o.status == "completed"
