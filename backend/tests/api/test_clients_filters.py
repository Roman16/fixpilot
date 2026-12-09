"""Spec 003 AC10-14: filters on GET /api/clients (visitFrom/visitTo, noVisitDays, inProgress)."""
import datetime as dt
from zoneinfo import ZoneInfo

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from tests.conftest import msg
from tests.contract.shapes import CLIENT_LIST_ITEM, PAGINATION, check
from tests.factories import ClientFactory, OrderFactory, VehicleFactory

pytestmark = pytest.mark.django_db

BAD_DATE = "Некоректна дата"
BAD_RANGE = "Дата початку не може бути пізніше дати завершення"
BAD_DAYS = "Некоректна кількість днів"
BAD_FLAG = "Некоректне значення фільтра"
KYIV = ZoneInfo("Europe/Kyiv")


def utc(day, hour=10, minute=0, second=0, month=5):
    return dt.datetime(2024, month, day, hour, minute, second, tzinfo=dt.timezone.utc)


def kyiv_midnight(d):
    return dt.datetime(d.year, d.month, d.day, tzinfo=KYIV)


def names(client, query=""):
    r = client.get(f"/api/clients?{query}")
    assert r.status_code == 200, r.content
    return [c["name"] for c in r.json()["data"]]


def client_with_order(user, status="new", name=None, with_vehicle=True, **extra):
    kw = {"name": name} if name else {}
    c = ClientFactory(user=user, **extra, **kw)
    OrderFactory(user=user, client=c, status=status,
                 vehicle=VehicleFactory(client=c) if with_vehicle else None)
    return c


# ---------------- AC10
def test_visit_range_inclusive_kyiv_days(auth_client, user):
    ClientFactory(user=user, name="before", visit_at=utc(10, 20, 59, 59))  # May 10 23:59:59 Kyiv
    ClientFactory(user=user, name="after", visit_at=utc(10, 21, 0, 0))  # May 11 00:00:00 Kyiv
    ClientFactory(user=user, name="never", visit_at=None)
    assert names(auth_client, "visitFrom=2024-05-11&visitTo=2024-05-11") == ["after"]
    assert names(auth_client, "visitTo=2024-05-10") == ["before"]
    assert names(auth_client, "visitFrom=2024-05-11") == ["after"]
    assert sorted(names(auth_client, "visitFrom=2024-05-10")) == ["after", "before"]


def test_visit_bounds_exclude_never_visited_and_total(auth_client, user):
    ClientFactory(user=user, name="never", visit_at=None)
    for d in (9, 10, 11, 12):
        ClientFactory(user=user, name=f"d{d}", visit_at=utc(d))
    for q in ("visitFrom=2024-05-10", "visitTo=2024-05-11", "visitFrom=2024-05-10&visitTo=2024-05-11"):
        assert "never" not in names(auth_client, q), q
    body = auth_client.get("/api/clients?visitFrom=2024-05-10&visitTo=2024-05-11").json()
    assert sorted(c["name"] for c in body["data"]) == ["d10", "d11"]
    assert body["pagination"]["total"] == 2


def test_visit_dst_aware(auth_client, user):
    ClientFactory(user=user, name="jan10", visit_at=utc(10, 21, 59, 59, month=1))
    ClientFactory(user=user, name="jan11", visit_at=utc(10, 22, 0, 0, month=1))
    assert names(auth_client, "visitFrom=2024-01-11&visitTo=2024-01-11") == ["jan11"]
    assert names(auth_client, "visitTo=2024-01-10") == ["jan10"]


# ---------------- AC11
def test_no_visit_days_never_or_older(auth_client, user):
    today = timezone.localdate()
    cutoff = kyiv_midnight(today - dt.timedelta(days=89))
    ClientFactory(user=user, name="never", visit_at=None)
    ClientFactory(user=user, name="old", visit_at=cutoff - dt.timedelta(seconds=1))
    ClientFactory(user=user, name="edge", visit_at=cutoff)
    ClientFactory(user=user, name="recent", visit_at=timezone.now())
    ClientFactory(user=user, name="ancient", visit_at=cutoff - dt.timedelta(days=400))
    assert sorted(names(auth_client, "noVisitDays=90")) == ["ancient", "never", "old"]


def test_no_visit_days_is_exact_complement_of_visit_from(auth_client, user):
    today = timezone.localdate()
    cutoff = kyiv_midnight(today - dt.timedelta(days=89))
    ClientFactory(user=user, name="never", visit_at=None)
    ClientFactory(user=user, name="old", visit_at=cutoff - dt.timedelta(seconds=1))
    ClientFactory(user=user, name="edge", visit_at=cutoff)
    ClientFactory(user=user, name="recent", visit_at=timezone.now())
    in_last = names(auth_client, f"visitFrom={today - dt.timedelta(days=89)}")
    assert sorted(in_last) == ["edge", "recent"]
    assert "edge" not in names(auth_client, "noVisitDays=90")
    all_names = {"never", "old", "edge", "recent"}
    assert set(in_last) | set(names(auth_client, "noVisitDays=90")) == all_names
    assert not set(in_last) & set(names(auth_client, "noVisitDays=90"))


def test_no_visit_days_one_means_not_visited_today(auth_client, user):
    today = timezone.localdate()
    ClientFactory(user=user, name="today", visit_at=timezone.now())
    ClientFactory(user=user, name="yesterday", visit_at=kyiv_midnight(today) - dt.timedelta(seconds=1))
    assert names(auth_client, "noVisitDays=1") == ["yesterday"]


def test_no_visit_days_bounds_accepted(auth_client, user):
    assert auth_client.get("/api/clients?noVisitDays=1").status_code == 200
    assert auth_client.get("/api/clients?noVisitDays=3650").status_code == 200


# ---------------- AC12
@pytest.mark.parametrize("value", ["0", "-5", "abc", "4000", "3651", "1.5", "9" * 30])
def test_no_visit_days_invalid_400(auth_client, user, value):
    ClientFactory(user=user)
    r = auth_client.get(f"/api/clients?noVisitDays={value}")
    assert r.status_code == 400
    assert msg(r) == BAD_DAYS


@pytest.mark.parametrize("query", [
    "visitFrom=2024-13-01", "visitFrom=10.05.2024", "visitFrom=20240510", "visitTo=abc",
    "visitTo=2024-02-30",
])
def test_visit_bad_dates_400(auth_client, user, query):
    ClientFactory(user=user)
    r = auth_client.get(f"/api/clients?{query}")
    assert r.status_code == 400
    assert msg(r) == BAD_DATE


def test_visit_reversed_range_400(auth_client, user):
    r = auth_client.get("/api/clients?visitFrom=2024-05-12&visitTo=2024-05-11")
    assert r.status_code == 400
    assert msg(r) == BAD_RANGE


def test_empty_values_equal_absent(auth_client, user):
    ClientFactory(user=user, name="a", visit_at=None)
    ClientFactory(user=user, name="b", visit_at=utc(10))
    base = names(auth_client)
    assert sorted(base) == ["a", "b"]
    for q in ("visitFrom=", "visitTo=", "noVisitDays=", "inProgress=",
              "visitFrom=&visitTo=&noVisitDays=&inProgress="):
        assert names(auth_client, q) == base, q


def test_no_visit_days_and_range_are_anded(auth_client, user):
    today = timezone.localdate()
    ClientFactory(user=user, name="never", visit_at=None)
    ClientFactory(user=user, name="old", visit_at=kyiv_midnight(today - dt.timedelta(days=200)))
    ClientFactory(user=user, name="recent", visit_at=timezone.now())
    # old (>=90d ago) AND visited within the last 300 days -> only "old"; never is excluded by the range
    assert names(auth_client, f"noVisitDays=90&visitFrom={today - dt.timedelta(days=300)}") == ["old"]


# ---------------- AC13
def test_in_progress_true(auth_client, user):
    client_with_order(user, "new", name="new1")
    client_with_order(user, "completed", name="done")
    client_with_order(user, "archived", name="arch")
    ClientFactory(user=user, name="noorders")
    assert names(auth_client, "inProgress=true") == ["new1"]


def test_in_progress_requires_vehicle(auth_client, user):
    client_with_order(user, "new", name="novehicle", with_vehicle=False)
    client_with_order(user, "new", name="withvehicle")
    assert names(auth_client, "inProgress=true") == ["withvehicle"]


def test_in_progress_no_duplicates_and_total(auth_client, user):
    c = ClientFactory(user=user, name="two")
    for _ in range(2):
        OrderFactory(user=user, client=c, status="new", vehicle=VehicleFactory(client=c))
    client_with_order(user, "new", name="one")
    body = auth_client.get("/api/clients?inProgress=true").json()
    assert sorted(x["name"] for x in body["data"]) == ["one", "two"]
    assert body["pagination"]["total"] == 2


def test_in_progress_mixed_statuses_counts_if_any_new(auth_client, user):
    c = ClientFactory(user=user, name="mixed")
    OrderFactory(user=user, client=c, status="completed", vehicle=VehicleFactory(client=c))
    OrderFactory(user=user, client=c, status="new", vehicle=VehicleFactory(client=c))
    assert names(auth_client, "inProgress=true") == ["mixed"]


def test_in_progress_false_returns_everyone(auth_client, user):
    client_with_order(user, "new", name="new1")
    ClientFactory(user=user, name="noorders")
    assert sorted(names(auth_client, "inProgress=false")) == ["new1", "noorders"]


@pytest.mark.parametrize("value", ["yes", "1", "on", "2"])
def test_in_progress_invalid_400(auth_client, user, value):
    r = auth_client.get(f"/api/clients?inProgress={value}")
    assert r.status_code == 400
    assert msg(r) == BAD_FLAG


# ---------------- AC14
def test_combined_filters_with_pagination(auth_client, user):
    today = timezone.localdate()
    old = kyiv_midnight(today - dt.timedelta(days=200))
    matching = []
    for i in range(5):
        matching.append(client_with_order(user, "new", name=f"Гарний {i}", visit_at=old,
                                          created_at=utc(1 + i)))
    # each violates exactly one condition
    client_with_order(user, "new", name="Гарний recent", visit_at=timezone.now())
    client_with_order(user, "completed", name="Гарний done", visit_at=old)
    client_with_order(user, "new", name="Інший 1", visit_at=old)
    client_with_order(user, "new", name="Гарний never", visit_at=None, created_at=utc(20))
    q = "inProgress=true&noVisitDays=90&search=Гарний&limit=2"
    p1 = auth_client.get(f"/api/clients?{q}&page=1").json()
    p3 = auth_client.get(f"/api/clients?{q}&page=3").json()
    newest = [c.name for c in sorted(matching, key=lambda c: c.created_at, reverse=True)]
    never_in = {"Гарний never"} | set(newest)
    assert p1["pagination"] == {"total": 6, "page": 1, "limit": 2, "pages": 3}
    assert {c["name"] for c in p1["data"]} <= never_in and len(p1["data"]) == 2
    assert len(p3["data"]) == 2
    # with visitFrom instead of noVisitDays, never-visited is excluded
    q2 = (f"inProgress=true&search=Гарний&visitFrom={today - dt.timedelta(days=300)}"
          f"&visitTo={today - dt.timedelta(days=100)}")
    assert sorted(names(auth_client, q2)) == sorted(newest)


def test_other_users_matching_clients_never_appear(auth_client, user, other_user):
    client_with_order(user, "new", name="mine", visit_at=None)
    client_with_order(other_user, "new", name="theirs", visit_at=None)
    assert names(auth_client, "inProgress=true&noVisitDays=90") == ["mine"]
    assert names(auth_client, "inProgress=true") == ["mine"]
    other_visit = ClientFactory(user=other_user, name="theirs2", visit_at=utc(12))
    assert other_visit.name not in names(auth_client, "visitFrom=2024-05-01&visitTo=2024-05-31")


def test_in_progress_ignores_other_users_orders_on_my_client(auth_client, user, other_user):
    c = ClientFactory(user=user, name="mine")
    OrderFactory(user=other_user, client=c, status="new", vehicle=VehicleFactory(client=c, user=other_user))
    assert names(auth_client, "inProgress=true") == []


def test_filtered_response_shape_unchanged(auth_client, user):
    c = client_with_order(user, "new", visit_at=utc(12))
    VehicleFactory(client=c)
    r = auth_client.get("/api/clients?inProgress=true&visitFrom=2024-05-01&visitTo=2024-05-31")
    assert r.status_code == 200
    body = r.json()
    check(body, {"data": [CLIENT_LIST_ITEM], "pagination": PAGINATION})
    assert len(body["data"]) == 1 and len(body["data"][0]["vehicles"]) == 2


def test_query_count_independent_of_row_count(auth_client, user):
    q = "/api/clients?inProgress=true&noVisitDays=90&limit=50"

    def run():
        with CaptureQueriesContext(connection) as ctx:
            r = auth_client.get(q)
        assert r.status_code == 200, r.content
        return len(ctx), r.json()["data"]

    for _ in range(2):
        c = client_with_order(user, "new", visit_at=None)
        VehicleFactory(client=c)
    n2, d2 = run()
    assert len(d2) == 2
    for _ in range(4):
        c = client_with_order(user, "new", visit_at=None)
        VehicleFactory(client=c)
    n6, d6 = run()
    assert len(d6) == 6
    assert n2 == n6
