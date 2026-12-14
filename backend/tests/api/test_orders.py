"""Plan step 9 / AC 10, 6, 12: E15-E18."""
import datetime as dt

import pytest
from django.utils import timezone

from tests.conftest import msg
from tests.contract.shapes import ORDER_PATCH, ORDER_WITH_REFS, PAGINATION, check
from tests.factories import (ClientFactory, EmployeeFactory, OrderFactory, VehicleFactory, add_material,
                             add_work, make_order)

pytestmark = pytest.mark.django_db


def ts(day):
    return dt.datetime(2024, 5, day, 10, tzinfo=dt.timezone.utc)


# ---------------- E15 list
def test_list_shape_and_joins(auth_client, user):
    emp = EmployeeFactory(user=user)
    o = make_order(user, works=[("Масло", 300, emp)], materials=[("Олива", 100, 2)], mileage=5000)
    r = auth_client.get("/api/orders")
    assert r.status_code == 200
    body = r.json()
    check(body, {"data": [ORDER_WITH_REFS], "pagination": PAGINATION})
    d = body["data"][0]
    assert d["id"] == str(o.pk) and d["clientId"] == str(o.client.pk) and d["vehicleId"] == str(o.vehicle.pk)
    assert d["client"]["id"] == str(o.client.pk) and d["vehicle"]["id"] == str(o.vehicle.pk)
    assert d["works"] == [{"name": "Масло", "price": 300, "employeeId": str(emp.pk), "payoutId": None}]
    assert d["materials"] == [{"name": "Олива", "price": 100, "count": 2}]
    assert body["pagination"] == {"total": 1, "page": 1, "limit": 20, "pages": 1}


def test_list_excludes_orders_without_client_or_vehicle(auth_client, user):
    OrderFactory(user=user, client=None, vehicle=VehicleFactory(user=user))
    OrderFactory(user=user, vehicle=None)
    good = OrderFactory(user=user)
    body = auth_client.get("/api/orders").json()
    assert [o["id"] for o in body["data"]] == [str(good.pk)]
    assert body["pagination"]["total"] == 1


def test_list_newest_first_and_pagination(auth_client, user):
    for i in range(1, 6):
        OrderFactory(user=user, created_at=ts(i), order_number=i)
    body = auth_client.get("/api/orders?page=2&limit=2").json()
    assert [o["orderNumber"] for o in body["data"]] == [3, 2]
    assert body["pagination"] == {"total": 5, "page": 2, "limit": 2, "pages": 3}


def test_list_search_fields(auth_client, user):
    c = ClientFactory(user=user, name="Богдан Шевченко", phone="+380631112233")
    v = VehicleFactory(client=c, brand="Ducati", model="Monster", plate="DU1234XX")
    match = OrderFactory(user=user, client=c, vehicle=v)
    OrderFactory(user=user)  # unrelated
    for term in ("шевченко", "1112233", "ducati", "monst", "du1234"):
        ids = [o["id"] for o in auth_client.get(f"/api/orders?search={term}").json()["data"]]
        assert ids == [str(match.pk)], term


def test_list_vehicle_filter_is_anded_with_search(auth_client, user):
    c = ClientFactory(user=user, name="Іван")
    va = VehicleFactory(client=c, brand="Aprilia")
    vb = VehicleFactory(client=c, brand="Benelli")
    oa = OrderFactory(user=user, client=c, vehicle=va)
    OrderFactory(user=user, client=c, vehicle=vb)
    ids = lambda q: [o["id"] for o in auth_client.get(f"/api/orders?{q}").json()["data"]]  # noqa: E731
    assert ids(f"vehicleId={va.pk}") == [str(oa.pk)]
    assert ids(f"vehicleId={va.pk}&search=Іван") == [str(oa.pk)]  # both conditions hold
    assert ids(f"vehicleId={va.pk}&search=Benelli") == []  # OR semantics would return the Benelli order


def test_list_isolated(auth_client, other_user):
    OrderFactory(user=other_user)
    body = auth_client.get("/api/orders").json()
    assert body["data"] == [] and body["pagination"]["total"] == 0


# ---------------- E16 create
def payload(client, vehicle, **kw):
    base = {"clientId": str(client.pk), "vehicleId": str(vehicle.pk), "mileage": 12000,
            "works": [{"name": "Заміна масла", "price": 300}],
            "materials": [{"name": "Олива", "price": 100, "count": 2}]}
    base.update(kw)
    return base


@pytest.fixture
def cv(user):
    c = ClientFactory(user=user)
    return c, VehicleFactory(client=c)


def test_create_shape_and_basic_side_effects(auth_client, user, cv):
    c, v = cv
    before = timezone.now()
    r = auth_client.post("/api/orders", payload(c, v), format="json")
    assert r.status_code == 201
    body = r.json()
    check(body, {"message": str, "data": ORDER_WITH_REFS})
    assert body["message"] == "Замовлення створено успішно"
    d = body["data"]
    assert d["status"] == "new" and d["orderNumber"] == 1 and d["closedAt"] is None
    assert d["userId"] == str(user.pk) and d["mileage"] == 12000
    assert d["works"] == [{"name": "Заміна масла", "price": 300, "employeeId": None, "payoutId": None}]
    c.refresh_from_db()
    assert c.visit_at is not None and c.visit_at >= before


def test_create_ignores_empty_form_rows(auth_client, user, cv):
    """The frontend always sends a blank row per list, e.g. materials [{count: null, price: null}] and works [{}]."""
    c, v = cv
    r = auth_client.post("/api/orders", payload(
        c, v, works=[{"name": "Заміна масла", "price": 500}, {}],
        materials=[{"count": None, "price": None}]), format="json")
    assert r.status_code == 201, r.json()
    d = r.json()["data"]
    assert [w["name"] for w in d["works"]] == ["Заміна масла"]
    assert d["materials"] == []


def test_create_with_only_empty_rows(auth_client, user, cv):
    c, v = cv
    r = auth_client.post("/api/orders", payload(c, v, works=[{}], materials=[{}]), format="json")
    assert r.status_code == 201, r.json()
    assert r.json()["data"]["works"] == [] and r.json()["data"]["materials"] == []


def test_null_price_and_count_are_defaulted(auth_client, user, cv):
    c, v = cv
    r = auth_client.post("/api/orders", payload(
        c, v, works=[{"name": "Діагностика", "price": None}],
        materials=[{"name": "Олива", "price": None, "count": None}]), format="json")
    assert r.status_code == 201, r.json()
    d = r.json()["data"]
    assert d["works"][0]["price"] == 0
    assert d["materials"][0]["price"] == 0 and d["materials"][0]["count"] == 1


def test_patch_ignores_empty_form_rows(auth_client, user):
    o = OrderFactory(user=user)
    r = auth_client.patch(f"/api/orders/{o.pk}", {"works": [{"name": "Робота", "price": 10}, {}],
                                                  "materials": [{"count": None, "price": None}]}, format="json")
    assert r.status_code == 200, r.json()
    assert [w["name"] for w in r.json()["works"]] == ["Робота"] and r.json()["materials"] == []


def test_order_number_is_per_user_max_plus_one(auth_client, other_client, user, other_user, cv):
    c, v = cv
    OrderFactory(user=user, client=c, vehicle=v, order_number=41)
    OrderFactory(user=user, client=c, vehicle=v, order_number=7)  # not the newest, number is max+1
    assert auth_client.post("/api/orders", payload(c, v), format="json").json()["data"]["orderNumber"] == 42
    # other tenant: independent numbering, even though user already has 42
    oc = ClientFactory(user=other_user)
    ov = VehicleFactory(client=oc)
    r = other_client.post("/api/orders", payload(oc, ov), format="json")
    assert r.json()["data"]["orderNumber"] == 1


@pytest.mark.parametrize("initial,order_mileage,expected", [(None, 12000, 12000), (10000, 12000, 12000),
                                                           (10000, 8000, 10000), (10000, 10000, 10000)])
def test_vehicle_mileage_only_raised(auth_client, cv, initial, order_mileage, expected):
    c, v = cv
    type(v).objects.filter(pk=v.pk).update(mileage=initial)
    auth_client.post("/api/orders", payload(c, v, mileage=order_mileage), format="json")
    v.refresh_from_db()
    assert v.mileage == expected


def test_template_created_with_defaults_and_new_works_appended(auth_client, user, cv):
    from apps.crm.models import ServiceTemplate
    c, v = cv
    works = [{"name": "  Нова робота  ", "price": 100}, {"name": "Нова робота", "price": 100},
             {"name": "Заміна моторного масла", "price": 300}, {"name": "   ", "price": 1}]
    assert not ServiceTemplate.objects.filter(user=user).exists()
    r = auth_client.post("/api/orders", payload(c, v, works=works), format="json")
    assert r.status_code == 201
    t = ServiceTemplate.objects.get(user=user)
    assert len(t.works) == 21  # 20 defaults + one deduplicated new name
    assert t.works[0] == {"name": "Заміна моторного масла", "price": 300}
    assert t.works[-1]["name"] == "Нова робота"
    assert [w["name"] for w in t.works].count("Заміна моторного масла") == 1
    assert len(t.materials) == 16 and len(t.packages) == 5
    assert [p["name"] for p in t.packages][:2] == ["ТО базове", "ТО повне"]


def test_template_existing_gets_append_only(auth_client, user, cv):
    from apps.crm.models import ServiceTemplate
    c, v = cv
    ServiceTemplate.objects.create(user=user, works=[{"name": "Стара", "price": 1}], materials=[], packages=[])
    auth_client.post("/api/orders", payload(c, v, works=[{"name": "Стара", "price": 5},
                                                          {"name": "Інша", "price": 7}]), format="json")
    t = ServiceTemplate.objects.get(user=user)
    assert [w["name"] for w in t.works] == ["Стара", "Інша"]


def test_create_with_own_employee(auth_client, user, cv):
    c, v = cv
    emp = EmployeeFactory(user=user)
    r = auth_client.post("/api/orders", payload(c, v, works=[{"name": "A", "price": 1, "employeeId": str(emp.pk)}]),
                         format="json")
    assert r.status_code == 201 and r.json()["data"]["works"][0]["employeeId"] == str(emp.pk)


def test_create_rejects_foreign_ids(auth_client, user, other_user, cv):
    from apps.crm.models import Order, ServiceTemplate
    c, v = cv
    fc = ClientFactory(user=other_user)
    fv = VehicleFactory(client=fc)
    femp = EmployeeFactory(user=other_user)
    bad = [payload(fc, v), payload(c, fv),
           payload(c, v, works=[{"name": "A", "price": 1, "employeeId": str(femp.pk)}])]
    for body in bad:
        r = auth_client.post("/api/orders", body, format="json")
        assert r.status_code == 400 and msg(r)
    assert Order.objects.count() == 0
    assert not ServiceTemplate.objects.exists()
    fc.refresh_from_db()
    assert fc.visit_at is None


# ---------------- E17 patch
def test_patch_replaces_works_and_materials(auth_client, user):
    from apps.crm.models import OrderMaterial, OrderWork
    emp = EmployeeFactory(user=user)
    o = make_order(user, works=[("Старе1", 1, None), ("Старе2", 2, None)], materials=[("М", 5, 1)])
    r = auth_client.patch(f"/api/orders/{o.pk}", {
        "status": "completed", "mileage": 20000, "closedAt": "2024-05-20T10:00:00Z",
        "works": [{"name": "Нове", "price": 250, "employeeId": str(emp.pk)}],
        "materials": [{"name": "Нм", "price": 10, "count": 3}]}, format="json")
    assert r.status_code == 200
    check(r.json(), ORDER_PATCH)
    d = r.json()
    assert d["status"] == "completed" and d["mileage"] == 20000 and d["closedAt"].startswith("2024-05-20")
    assert d["works"] == [{"name": "Нове", "price": 250, "employeeId": str(emp.pk), "payoutId": None}]
    assert d["materials"] == [{"name": "Нм", "price": 10, "count": 3}]
    assert OrderWork.objects.filter(order=o).count() == 1 and OrderMaterial.objects.filter(order=o).count() == 1


def test_completing_without_closed_at_sets_it(auth_client, user):
    """The edit modal sends only status=completed; the list button also sends closedAt."""
    o = OrderFactory(user=user)
    r = auth_client.patch(f"/api/orders/{o.pk}", {"status": "completed", "closedAt": None}, format="json")
    assert r.status_code == 200
    assert r.json()["status"] == "completed" and r.json()["closedAt"] is not None


def test_completing_keeps_explicit_closed_at(auth_client, user):
    o = OrderFactory(user=user)
    r = auth_client.patch(f"/api/orders/{o.pk}", {"status": "completed", "closedAt": "2026-01-02T10:00:00Z"},
                          format="json")
    assert r.json()["closedAt"].startswith("2026-01-02T10:00:00")


def test_patch_404_foreign_and_missing(auth_client, other_user):
    foreign = OrderFactory(user=other_user, status="new")
    for pk in (foreign.pk, 99999999):
        r = auth_client.patch(f"/api/orders/{pk}", {"status": "completed", "works": [], "materials": []},
                              format="json")
        assert r.status_code == 404
        assert r.json() == {"message": "Замовлення не знайдено або оновлення не вдалося"}
    foreign.refresh_from_db()
    assert foreign.status == "new"


def test_patch_invalid_status_400_and_foreign_employee_400_leaves_data(auth_client, user, other_user):
    femp = EmployeeFactory(user=other_user)
    o = make_order(user, works=[("Keep", 1, None)])
    r = auth_client.patch(f"/api/orders/{o.pk}", {"status": "bogus", "works": [], "materials": []}, format="json")
    assert r.status_code == 400 and msg(r)
    r = auth_client.patch(f"/api/orders/{o.pk}", {"status": "new", "materials": [],
                          "works": [{"name": "X", "price": 1, "employeeId": str(femp.pk)}]}, format="json")
    assert r.status_code == 400 and msg(r)
    assert [w.name for w in o.works.all()] == ["Keep"]


# ---------------- E18 delete
def test_delete_order(auth_client, user):
    from apps.crm.models import Order, OrderWork
    o = make_order(user, works=[("A", 1, None)])
    r = auth_client.delete(f"/api/orders/{o.pk}")
    assert r.status_code == 200 and r.json() == {"message": "Замовлення успішно видалене"}
    assert not Order.objects.exists() and not OrderWork.objects.exists()


def test_delete_order_404(auth_client, other_user):
    from apps.crm.models import Order
    foreign = OrderFactory(user=other_user)
    for pk in (foreign.pk, 99999999):
        r = auth_client.delete(f"/api/orders/{pk}")
        assert r.status_code == 404 and r.json() == {"message": "Замовлення не знайдено або вже видалено"}
    assert Order.objects.filter(pk=foreign.pk).exists()


# employee ("майстер") is optional: the form sends "" when none is chosen
@pytest.mark.parametrize("empty", ["", None, "  "])
def test_create_and_patch_accept_empty_employee_id(auth_client, user, cv, empty):
    c, v = cv
    r = auth_client.post("/api/orders", payload(
        c, v, works=[{"name": "Заміна масла", "price": 300, "employeeId": empty}]), format="json")
    assert r.status_code == 201, r.json()
    d = r.json()["data"]
    assert d["works"][0]["employeeId"] is None
    r = auth_client.patch(f"/api/orders/{d['id']}", {
        "works": [{"name": "Робота", "price": 10, "employeeId": empty}]}, format="json")
    assert r.status_code == 200, r.json()
    assert r.json()["works"][0]["employeeId"] is None


def test_patch_clears_employee_with_empty_string(auth_client, user):
    emp = EmployeeFactory(user=user)
    o = make_order(user, works=[("Масло", 300, emp)])
    r = auth_client.patch(f"/api/orders/{o.pk}", {
        "works": [{"name": "Масло", "price": 300, "employeeId": ""}]}, format="json")
    assert r.status_code == 200, r.json()
    assert r.json()["works"][0]["employeeId"] is None
