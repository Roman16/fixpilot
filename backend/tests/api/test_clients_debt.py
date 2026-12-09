import pytest

from tests.conftest import msg
from tests.factories import ClientFactory, make_order

pytestmark = pytest.mark.django_db


def debts(client, query=""):
    r = client.get(f"/api/clients?{query}")
    assert r.status_code == 200, r.content
    return {c["name"]: c["debt"] for c in r.json()["data"]}


def test_debt_only_for_finished_unpaid_orders(auth_client, user):
    a, b, c = (ClientFactory(user=user, name=n) for n in ("A", "B", "C"))
    done = make_order(user, client=a, status="completed", works=[("w", 1000, None)])
    make_order(user, client=a, status="archived", works=[("w", 500, None)])
    make_order(user, client=b, status="new", works=[("w", 700, None)])      # not finished: no debt
    paid = make_order(user, client=c, status="completed", works=[("w", 300, None)])
    auth_client.post(f"/api/orders/{paid.pk}/payments", {"amount": 300, "method": "cash"}, format="json")
    auth_client.post(f"/api/orders/{done.pk}/payments", {"amount": 400, "method": "card"}, format="json")
    assert debts(auth_client) == {"A": 1100, "B": 0, "C": 0}


def test_has_debt_filter(auth_client, user):
    a = ClientFactory(user=user, name="A")
    ClientFactory(user=user, name="B")
    make_order(user, client=a, status="completed", works=[("w", 100, None)])
    assert list(debts(auth_client, "hasDebt=true")) == ["A"]
    assert len(debts(auth_client, "hasDebt=false")) == 2
    assert msg(auth_client.get("/api/clients?hasDebt=oops")) == "Некоректне значення фільтра"


def test_other_users_debt_not_counted(auth_client, user, other_user):
    mine = ClientFactory(user=user, name="mine")
    theirs = ClientFactory(user=other_user, name="theirs")
    make_order(other_user, client=theirs, status="completed", works=[("w", 999, None)])
    assert debts(auth_client) == {"mine": 0}
