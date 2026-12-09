"""Payments, debts, payment filter and order duplication."""
import pytest

from tests.conftest import msg
from tests.factories import ClientFactory, EmployeeFactory, make_order

pytestmark = pytest.mark.django_db


def order_1000(user, **kw):
    return make_order(user, client=ClientFactory(user=user), works=[("w", 800, None)], materials=[("m", 100, 2)], **kw)


def pay(client, order, amount, method="cash"):
    return client.post(f"/api/orders/{order.pk}/payments", {"amount": amount, "method": method}, format="json")


def test_new_order_is_unpaid(auth_client, user):
    o = order_1000(user)
    d = auth_client.get("/api/orders").json()["data"][0]
    assert (d["total"], d["paid"], d["paymentStatus"], d["payments"]) == (1000, 0, "unpaid", [])


def test_partial_then_full_payment(auth_client, user):
    o = order_1000(user)
    r = pay(auth_client, o, 400, "card")
    assert r.status_code == 201
    d = r.json()["data"]
    assert (d["paid"], d["paymentStatus"], d["payments"][0]["method"]) == (400, "partial", "card")
    d = pay(auth_client, o, 600).json()["data"]
    assert (d["paid"], d["paymentStatus"]) == (1000, "paid")


@pytest.mark.parametrize("amount", [0, -5, 1000.01])
def test_invalid_amounts_rejected(auth_client, user, amount):
    o = order_1000(user)
    assert pay(auth_client, o, amount).status_code == 400


def test_overpay_message(auth_client, user):
    o = order_1000(user)
    pay(auth_client, o, 900)
    assert msg(pay(auth_client, o, 200)) == "Сума оплати перевищує борг за замовленням"


def test_unknown_method_rejected(auth_client, user):
    o = order_1000(user)
    assert pay(auth_client, o, 10, "bitcoin").status_code == 400


def test_delete_payment_reopens_debt(auth_client, user):
    o = order_1000(user)
    d = pay(auth_client, o, 1000).json()["data"]
    r = auth_client.delete(f"/api/orders/{o.pk}/payments/{d['payments'][0]['id']}")
    assert r.status_code == 200 and r.json()["data"]["paymentStatus"] == "unpaid"
    assert auth_client.delete(f"/api/orders/{o.pk}/payments/999999").status_code == 404


def test_other_users_order_is_404(auth_client, other_user):
    o = make_order(other_user, client=ClientFactory(user=other_user), works=[("w", 100, None)])
    assert pay(auth_client, o, 10).status_code == 404
    assert auth_client.post(f"/api/orders/{o.pk}/duplicate").status_code == 404


def test_payment_filter(auth_client, user):
    unpaid, partial, paid = order_1000(user), order_1000(user), order_1000(user)
    pay(auth_client, partial, 1)
    pay(auth_client, paid, 1000)

    def ids(q):
        return sorted(o["id"] for o in auth_client.get(f"/api/orders?payment={q}").json()["data"])

    assert ids("unpaid") == [str(unpaid.pk)]
    assert ids("partial") == [str(partial.pk)]
    assert ids("paid") == [str(paid.pk)]
    assert ids("unpaid,partial") == sorted([str(unpaid.pk), str(partial.pk)])
    r = auth_client.get("/api/orders?payment=oops")
    assert r.status_code == 400 and msg(r) == "Некоректний статус оплати"


def test_dashboard_debt(auth_client, user):
    done = order_1000(user, status="completed")
    pay(auth_client, done, 250)
    order_1000(user, status="new")  # not finished: not a debt yet
    d = auth_client.get("/api/dashboard").json()
    assert (d["kpis"]["debt"], d["kpis"]["debtOrders"]) == (750, 1)
    assert [x["debt"] for x in d["debtors"]] == [750]


def test_duplicate_copies_lines_not_payments(auth_client, user):
    emp = EmployeeFactory(user=user)
    src = make_order(user, client=ClientFactory(user=user), status="completed", mileage=5000,
                     works=[("Заміна масла", 300, emp)], materials=[("Масло", 350, 1.5)])
    pay(auth_client, src, 100)
    r = auth_client.post(f"/api/orders/{src.pk}/duplicate")
    assert r.status_code == 201
    d = r.json()["data"]
    assert d["id"] != str(src.pk) and d["orderNumber"] == src.order_number + 1
    assert (d["status"], d["mileage"], d["paid"], d["payments"]) == ("new", None, 0, [])
    assert (d["clientId"], d["vehicleId"]) == (str(src.client_id), str(src.vehicle_id))
    assert [(w["name"], w["price"], w["employeeId"], w["payoutId"]) for w in d["works"]] == \
           [("Заміна масла", 300, str(emp.pk), None)]
    assert [(m["name"], m["price"], m["count"]) for m in d["materials"]] == [("Масло", 350, 1.5)]
    assert d["total"] == 300 + 525
