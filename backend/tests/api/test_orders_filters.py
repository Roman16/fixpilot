"""Spec 003 AC1-9: filters on GET /api/orders (status, dateFrom/dateTo, employeeId)."""
import datetime as dt

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from tests.conftest import msg
from tests.contract.shapes import ORDER_WITH_REFS, PAGINATION, check
from tests.factories import ClientFactory, EmployeeFactory, OrderFactory, VehicleFactory, make_order

pytestmark = pytest.mark.django_db

BAD_STATUS = "Некоректний статус замовлення"
BAD_DATE = "Некоректна дата"
BAD_RANGE = "Дата початку не може бути пізніше дати завершення"
NO_EMP = "Працівника не знайдено"


def utc(day, hour=10, minute=0, second=0, month=5):
    return dt.datetime(2024, month, day, hour, minute, second, tzinfo=dt.timezone.utc)


def ids(client, query=""):
    r = client.get(f"/api/orders?{query}")
    assert r.status_code == 200, r.content
    return [o["id"] for o in r.json()["data"]]


def sid(*orders):
    return [str(o.pk) for o in orders]


# ---------------- AC1
def test_status_single_and_multi(auth_client, user):
    n = OrderFactory(user=user, status="new")
    c = OrderFactory(user=user, status="completed")
    a = OrderFactory(user=user, status="archived")
    assert sorted(ids(auth_client, "status=new")) == sid(n)
    assert sorted(ids(auth_client, "status=new,archived")) == sorted(sid(n, a))
    assert sorted(ids(auth_client, "status=completed")) == sid(c)
    assert sorted(ids(auth_client, "status=new,completed,archived")) == sorted(sid(n, c, a))


def test_status_total_matches_filtered_count(auth_client, user):
    for _ in range(3):
        OrderFactory(user=user, status="new")
    OrderFactory(user=user, status="archived")
    OrderFactory(user=user, status="completed")
    p = auth_client.get("/api/orders?status=new,archived&limit=2").json()["pagination"]
    assert p == {"total": 4, "page": 1, "limit": 2, "pages": 2}


# ---------------- AC2
@pytest.mark.parametrize("value", ["bogus", "new,bogus", "NEW"])
def test_status_invalid_is_400(auth_client, user, value):
    OrderFactory(user=user)
    r = auth_client.get(f"/api/orders?status={value}")
    assert r.status_code == 400
    assert msg(r) == BAD_STATUS


def test_empty_values_equal_absent(auth_client, user):
    OrderFactory(user=user, status="new", created_at=utc(1))
    OrderFactory(user=user, status="archived", created_at=utc(2))
    everything = ids(auth_client)
    assert len(everything) == 2
    assert ids(auth_client, "status=") == everything
    assert ids(auth_client, "dateFrom=&dateTo=") == everything
    assert ids(auth_client, "employeeId=") == everything
    assert ids(auth_client, "status=&dateFrom=&dateTo=&employeeId=") == everything


# ---------------- AC3
@pytest.fixture
def midnight_orders(user):
    before = OrderFactory(user=user, created_at=utc(10, 20, 59, 59))  # May 10 23:59:59 Kyiv
    after = OrderFactory(user=user, created_at=utc(10, 21, 0, 0))  # May 11 00:00:00 Kyiv
    return before, after


def test_period_single_kyiv_day(auth_client, midnight_orders):
    before, after = midnight_orders
    assert ids(auth_client, "dateFrom=2024-05-11&dateTo=2024-05-11") == sid(after)
    assert ids(auth_client, "dateFrom=2024-05-10&dateTo=2024-05-10") == sid(before)


def test_period_dateTo_alone_is_inclusive_whole_day(auth_client, midnight_orders):
    before, after = midnight_orders
    assert ids(auth_client, "dateTo=2024-05-10") == sid(before)
    assert sorted(ids(auth_client, "dateTo=2024-05-11")) == sorted(sid(before, after))


def test_period_dateFrom_alone(auth_client, midnight_orders):
    before, after = midnight_orders
    assert ids(auth_client, "dateFrom=2024-05-11") == sid(after)
    assert sorted(ids(auth_client, "dateFrom=2024-05-10")) == sorted(sid(before, after))
    assert ids(auth_client, "dateFrom=2024-05-12") == []


def test_period_range_and_total(auth_client, user):
    for d in (9, 10, 11, 12):
        OrderFactory(user=user, created_at=utc(d))
    body = auth_client.get("/api/orders?dateFrom=2024-05-10&dateTo=2024-05-11").json()
    assert len(body["data"]) == 2 and body["pagination"]["total"] == 2


def test_period_uses_dst_aware_offset(auth_client, user):
    # January: Kyiv is UTC+2, so 22:00Z on Jan 10 is already Jan 11 00:00 Kyiv.
    jan10 = OrderFactory(user=user, created_at=utc(10, 21, 59, 59, month=1))
    jan11 = OrderFactory(user=user, created_at=utc(10, 22, 0, 0, month=1))
    assert ids(auth_client, "dateFrom=2024-01-11&dateTo=2024-01-11") == sid(jan11)
    assert ids(auth_client, "dateTo=2024-01-10") == sid(jan10)


# ---------------- AC4
@pytest.mark.parametrize("query", [
    "dateFrom=2024-13-01", "dateFrom=10.05.2024", "dateFrom=20240510", "dateTo=abc",
    "dateTo=2024-02-30", "dateFrom=2024-5-1", "dateTo=2024-05-10T00:00:00",
])
def test_bad_dates_400(auth_client, user, query):
    OrderFactory(user=user)
    r = auth_client.get(f"/api/orders?{query}")
    assert r.status_code == 400
    assert msg(r) == BAD_DATE


def test_reversed_range_400(auth_client, user):
    OrderFactory(user=user)
    r = auth_client.get("/api/orders?dateFrom=2024-05-12&dateTo=2024-05-11")
    assert r.status_code == 400
    assert msg(r) == BAD_RANGE


def test_equal_dates_not_reversed(auth_client, user):
    assert auth_client.get("/api/orders?dateFrom=2024-05-11&dateTo=2024-05-11").status_code == 200


# ---------------- AC5
def test_master_filter_any_work_matches(auth_client, user):
    a = EmployeeFactory(user=user)
    b = EmployeeFactory(user=user)
    only_a = make_order(user, works=[("w", 100, a)])
    both = make_order(user, works=[("w1", 100, b), ("w2", 100, a)])
    only_b = make_order(user, works=[("w", 100, b)])
    no_emp = make_order(user, works=[("w", 100, None)])
    no_works = make_order(user)
    assert sorted(ids(auth_client, f"employeeId={a.pk}")) == sorted(sid(only_a, both))
    assert sorted(ids(auth_client, f"employeeId={b.pk}")) == sorted(sid(both, only_b))
    assert not {str(no_emp.pk), str(no_works.pk)} & set(ids(auth_client, f"employeeId={a.pk}"))


def test_master_filter_no_duplicates_and_total(auth_client, user):
    a = EmployeeFactory(user=user)
    b = EmployeeFactory(user=user)
    dup = make_order(user, works=[("w1", 100, a), ("w2", 200, a), ("w3", 50, b)])
    make_order(user, works=[("w", 10, b)])
    body = auth_client.get(f"/api/orders?employeeId={a.pk}").json()
    assert [o["id"] for o in body["data"]] == sid(dup)
    assert body["pagination"]["total"] == 1
    # the full works list of the matched order is still returned (not just A's works)
    assert len(body["data"][0]["works"]) == 3


# ---------------- AC6
def test_master_foreign_unknown_nonnumeric_400(auth_client, user, other_user):
    make_order(user)
    foreign = EmployeeFactory(user=other_user)
    deleted = EmployeeFactory(user=user)
    gone_id = deleted.pk
    deleted.delete()
    for value in (str(foreign.pk), "999999", str(gone_id), "abc", "1.5", "-1"):
        r = auth_client.get(f"/api/orders?employeeId={value}")
        assert r.status_code == 400, value
        assert msg(r) == NO_EMP, value


# ---------------- AC7
def test_combined_filters_anded_with_pagination(auth_client, user):
    emp = EmployeeFactory(user=user)
    other_emp = EmployeeFactory(user=user)
    c = ClientFactory(user=user, name="Тарас Комбо")
    v = VehicleFactory(client=c, brand="Suzuki")
    v2 = VehicleFactory(client=c, brand="Kawasaki")
    matching = [
        make_order(user, client=c, vehicle=v, status=st, works=[("w", 1, emp)], created_at=utc(d),
                   order_number=100 + d)
        for d, st in ((10, "new"), (11, "archived"), (12, "new"), (13, "archived"), (14, "new"))
    ]
    # each of these violates exactly one condition
    make_order(user, client=c, vehicle=v, status="completed", works=[("w", 1, emp)], created_at=utc(12), order_number=1)
    make_order(user, client=c, vehicle=v, status="new", works=[("w", 1, emp)], created_at=utc(2), order_number=2)
    make_order(user, client=c, vehicle=v, status="new", works=[("w", 1, emp)], created_at=utc(25), order_number=3)
    make_order(user, client=c, vehicle=v, status="new", works=[("w", 1, other_emp)], created_at=utc(12), order_number=4)
    make_order(user, client=c, vehicle=v2, status="new", works=[("w", 1, emp)], created_at=utc(12), order_number=5)
    other_client = ClientFactory(user=user, name="Інший")
    make_order(user, client=other_client, vehicle=VehicleFactory(client=other_client, brand="Suzuki"),
               status="new", works=[("w", 1, emp)], created_at=utc(12), order_number=6)

    q = (f"status=new,archived&dateFrom=2024-05-10&dateTo=2024-05-20&employeeId={emp.pk}"
         f"&search=Комбо&vehicleId={v.pk}&limit=2")
    p1 = auth_client.get(f"/api/orders?{q}&page=1").json()
    p2 = auth_client.get(f"/api/orders?{q}&page=2").json()
    p3 = auth_client.get(f"/api/orders?{q}&page=3").json()
    newest_first = [str(o.pk) for o in reversed(matching)]
    assert [o["id"] for o in p1["data"]] == newest_first[:2]
    assert [o["id"] for o in p2["data"]] == newest_first[2:4]
    assert [o["id"] for o in p3["data"]] == newest_first[4:]
    assert p2["pagination"] == {"total": 5, "page": 2, "limit": 2, "pages": 3}


def test_filters_anded_with_search_only(auth_client, user):
    c1 = ClientFactory(user=user, name="Алфавіт")
    c2 = ClientFactory(user=user, name="Бета")
    keep = make_order(user, client=c1, status="new")
    make_order(user, client=c1, status="archived")
    make_order(user, client=c2, status="new")
    assert ids(auth_client, "status=new&search=Алфавіт") == sid(keep)


# ---------------- AC8
def test_other_users_matching_orders_never_appear(auth_client, user, other_user):
    mine_emp = EmployeeFactory(user=user)
    theirs_emp = EmployeeFactory(user=other_user)
    mine = make_order(user, works=[("w", 1, mine_emp)], status="new", created_at=utc(12))
    make_order(other_user, works=[("w", 1, theirs_emp)], status="new", created_at=utc(12))
    q = "status=new&dateFrom=2024-05-01&dateTo=2024-05-31"
    assert ids(auth_client, q) == sid(mine)
    assert ids(auth_client, f"{q}&employeeId={mine_emp.pk}") == sid(mine)
    assert auth_client.get(f"/api/orders?{q}&employeeId={theirs_emp.pk}").status_code == 400


def test_filtered_response_shape_unchanged(auth_client, user):
    emp = EmployeeFactory(user=user)
    make_order(user, works=[("Масло", 300, emp)], materials=[("Олива", 100, 2)], created_at=utc(12))
    r = auth_client.get(f"/api/orders?status=new&dateFrom=2024-05-01&dateTo=2024-05-31&employeeId={emp.pk}")
    assert r.status_code == 200
    body = r.json()
    check(body, {"data": [ORDER_WITH_REFS], "pagination": PAGINATION})
    assert len(body["data"]) == 1


def test_unfiltered_still_ignores_nothing(auth_client, user):
    OrderFactory(user=user, status="completed")
    assert len(ids(auth_client)) == 1


# ---------------- AC9
def _count_queries(client, url):
    with CaptureQueriesContext(connection) as ctx:
        r = client.get(url)
    assert r.status_code == 200, r.content
    return len(ctx), r.json()


def test_query_count_independent_of_row_count(auth_client, user):
    emp = EmployeeFactory(user=user)
    q = (f"/api/orders?status=new,completed&dateFrom=2024-05-01&dateTo=2024-05-31&employeeId={emp.pk}"
         "&limit=50")

    def add(n):
        for i in range(n):
            make_order(user, status="new", works=[("w1", 1, emp), ("w2", 2, emp)],
                       materials=[("m", 1, 1)], created_at=utc(12))

    add(2)
    n2, body2 = _count_queries(auth_client, q)
    assert len(body2["data"]) == 2
    add(4)
    n6, body6 = _count_queries(auth_client, q)
    assert len(body6["data"]) == 6
    assert n2 == n6
