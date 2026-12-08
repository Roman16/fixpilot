"""Plan step 6 / AC 8, 6: E6-E12."""
import datetime as dt

import pytest

from tests.conftest import msg
from tests.contract.shapes import (CLIENT, CLIENT_LIST_ITEM, CLIENT_WITH_VEHICLES, PAGINATION, VEHICLE, check)
from tests.factories import ClientFactory, OrderFactory, VehicleFactory

pytestmark = pytest.mark.django_db


def ts(day):
    return dt.datetime(2024, 1, day, 12, tzinfo=dt.timezone.utc)


# ---------------- E6 list
def test_list_shape_with_vehicles_and_pagination(auth_client, user):
    c = ClientFactory(user=user, comment="vip")
    VehicleFactory(client=c, mileage=1000, vin="VIN1")
    r = auth_client.get("/api/clients")
    assert r.status_code == 200
    body = r.json()
    check(body, {"data": [CLIENT_LIST_ITEM], "pagination": PAGINATION})
    assert body["pagination"] == {"total": 1, "page": 1, "limit": 20, "pages": 1}
    item = body["data"][0]
    assert item["id"] == str(c.pk) and item["comment"] == "vip" and item["visitAt"] is None
    assert item["vehicles"][0]["mileage"] == 1000 and item["vehicles"][0]["vin"] == "VIN1"


def test_list_newest_first_and_page_math(auth_client, user):
    for i in range(1, 46):
        ClientFactory(user=user, name=f"C{i:02d}", created_at=ts(1) + dt.timedelta(minutes=i))
    r = auth_client.get("/api/clients?page=3&limit=20").json()
    assert r["pagination"] == {"total": 45, "page": 3, "limit": 20, "pages": 3}
    assert [c["name"] for c in r["data"]] == ["C05", "C04", "C03", "C02", "C01"]
    first = auth_client.get("/api/clients?limit=20").json()["data"]
    assert first[0]["name"] == "C45" and len(first) == 20


def test_list_search_name_and_phone_icontains(auth_client, user):
    ClientFactory(user=user, name="Іван Петренко", phone="+380501110000")
    ClientFactory(user=user, name="Марія", phone="+380679990000")
    by_name = auth_client.get("/api/clients?search=петренко").json()
    assert [c["name"] for c in by_name["data"]] == ["Іван Петренко"] and by_name["pagination"]["total"] == 1
    by_phone = auth_client.get("/api/clients?search=99900").json()
    assert [c["name"] for c in by_phone["data"]] == ["Марія"]


def test_list_is_tenant_isolated(auth_client, other_user):
    ClientFactory(user=other_user, name="Чужий")
    body = auth_client.get("/api/clients").json()
    assert body["data"] == [] and body["pagination"]["total"] == 0


# ---------------- E7 create
def test_create_with_vehicle(auth_client, user):
    r = auth_client.post("/api/clients", {
        "name": "Олег", "phone": "+380501234567", "comment": "c",
        "vehicles": [{"brand": "Yamaha", "model": "R6", "year": "2018", "mileage": 500,
                      "plate": "AA1111AA", "vin": "V"}]}, format="json")
    assert r.status_code == 201
    body = r.json()
    check(body, {"message": str, "data": CLIENT_WITH_VEHICLES})
    assert body["message"] == "Клієнт створений успішно"
    v = body["data"]["vehicles"][0]
    assert v["brand"] == "Yamaha" and v["mileage"] == 500
    assert v["clientId"] == body["data"]["id"] and v["userId"] == str(user.pk)
    assert body["data"]["visitAt"] is None


@pytest.mark.parametrize("vehicles", [None, [], [{"brand": "", "model": "x"}]])
def test_create_without_vehicle_when_first_brand_empty(auth_client, vehicles):
    payload = {"name": "Олег", "phone": "+380501234567", "comment": ""}
    if vehicles is not None:
        payload["vehicles"] = vehicles
    r = auth_client.post("/api/clients", payload, format="json")
    assert r.status_code == 201
    assert r.json()["data"]["vehicles"] == []
    from apps.crm.models import Vehicle
    assert Vehicle.objects.count() == 0


def test_create_duplicate_phone_same_user_400(auth_client, user):
    ClientFactory(user=user, phone="+380501234567")
    r = auth_client.post("/api/clients", {"name": "Дубль", "phone": "+380501234567", "comment": ""},
                         format="json")
    assert r.status_code == 400 and msg(r)


def test_create_same_phone_other_tenant_allowed(auth_client, other_user):
    ClientFactory(user=other_user, phone="+380501234567")
    r = auth_client.post("/api/clients", {"name": "Ok", "phone": "+380501234567", "comment": ""},
                         format="json")
    assert r.status_code == 201


def test_create_is_atomic_when_vehicle_invalid(auth_client):
    from apps.crm.models import Client
    r = auth_client.post("/api/clients", {
        "name": "Атом", "phone": "+380500000001", "comment": "",
        "vehicles": [{"brand": "Honda", "model": "X", "mileage": "not-a-number"}]}, format="json")
    assert r.status_code == 400
    assert Client.objects.count() == 0


# ---------------- E8 patch
def test_patch_client(auth_client, user):
    c = ClientFactory(user=user)
    r = auth_client.patch(f"/api/clients/{c.pk}", {"name": "Нове", "phone": "+380509998877",
                                                   "comment": "оновлено"}, format="json")
    assert r.status_code == 200
    check(r.json(), CLIENT)
    assert r.json()["name"] == "Нове" and r.json()["comment"] == "оновлено"
    c.refresh_from_db()
    assert c.phone == "+380509998877"


def test_patch_client_not_found_and_foreign(auth_client, other_user):
    foreign = ClientFactory(user=other_user, name="Чужий")
    for pk in (foreign.pk, 99999999):
        r = auth_client.patch(f"/api/clients/{pk}", {"name": "X", "phone": "1", "comment": ""}, format="json")
        assert r.status_code == 404
        assert r.json() == {"message": "Клієнта не знайдено або оновлення не вдалося"}
    foreign.refresh_from_db()
    assert foreign.name == "Чужий"


# ---------------- E9 delete
def test_delete_client_cascades(auth_client, user):
    from apps.crm.models import Order, Vehicle
    o = OrderFactory(user=user)
    r = auth_client.delete(f"/api/clients/{o.client.pk}")
    assert r.status_code == 200 and r.json() == {"message": "Клієнт успішно видалений"}
    assert Vehicle.objects.count() == 0 and Order.objects.count() == 0


def test_delete_client_404(auth_client, other_user):
    from apps.crm.models import Client
    foreign = ClientFactory(user=other_user)
    for pk in (foreign.pk, 99999999):
        r = auth_client.delete(f"/api/clients/{pk}")
        assert r.status_code == 404 and r.json() == {"message": "Клієнта не знайдено або вже видалено"}
    assert Client.objects.filter(pk=foreign.pk).exists()


# ---------------- E10 create vehicle
def test_create_vehicle(auth_client, user):
    c = ClientFactory(user=user)
    r = auth_client.post(f"/api/clients/{c.pk}/vehicles", {
        "brand": "Suzuki", "model": "GSX", "year": "2020", "mileage": 100, "plate": "BB2222BB",
        "vin": "XYZ"}, format="json")
    assert r.status_code == 201
    check(r.json(), {"message": str, "data": VEHICLE})
    assert r.json()["message"] == "Транспортний засіб створений успішно"
    d = r.json()["data"]
    assert d["clientId"] == str(c.pk) and d["userId"] == str(user.pk) and d["brand"] == "Suzuki"
    assert isinstance(d["shareToken"], str) and len(d["shareToken"]) == 32


def test_create_vehicle_for_foreign_client_404(auth_client, other_user):
    from apps.crm.models import Vehicle
    foreign = ClientFactory(user=other_user)
    r = auth_client.post(f"/api/clients/{foreign.pk}/vehicles", {"brand": "A", "model": "B"}, format="json")
    assert r.status_code == 404 and msg(r)
    assert Vehicle.objects.count() == 0


# ---------------- E11 delete vehicle
def test_delete_vehicle_cascades_orders(auth_client, user):
    from apps.crm.models import Order, Vehicle
    o = OrderFactory(user=user)
    r = auth_client.delete(f"/api/clients/{o.client.pk}/vehicles/{o.vehicle.pk}")
    assert r.status_code == 200 and r.json() == {"message": "ТЗ успішно видалений"}
    assert Vehicle.objects.count() == 0 and Order.objects.count() == 0


def test_delete_vehicle_404_cases(auth_client, user, other_user):
    from apps.crm.models import Vehicle
    mine = VehicleFactory(client=ClientFactory(user=user))
    foreign = VehicleFactory(client=ClientFactory(user=other_user))
    cases = [(foreign.client.pk, foreign.pk), (mine.client.pk, 99999999),
             (ClientFactory(user=user).pk, mine.pk)]  # vehicle under the wrong client
    for client_pk, veh_pk in cases:
        r = auth_client.delete(f"/api/clients/{client_pk}/vehicles/{veh_pk}")
        assert r.status_code == 404 and r.json() == {"message": "ТЗ не знайдено або вже видалено"}
    assert Vehicle.objects.count() == 2


# ---------------- E12 patch vehicle
def test_patch_vehicle(auth_client, user):
    v = VehicleFactory(client=ClientFactory(user=user))
    r = auth_client.patch(f"/api/vehicles/{v.pk}", {"brand": "BMW", "model": "R1250", "year": "2021",
                                                    "mileage": 777, "plate": "CC3333CC", "vin": "Z"},
                          format="json")
    assert r.status_code == 200
    check(r.json(), VEHICLE)
    assert (r.json()["brand"], r.json()["mileage"]) == ("BMW", 777)
    v.refresh_from_db()
    assert v.plate == "CC3333CC"


def test_patch_vehicle_404_foreign_and_missing(auth_client, other_user):
    foreign = VehicleFactory(client=ClientFactory(user=other_user), brand="Orig")
    for pk in (foreign.pk, 99999999):
        r = auth_client.patch(f"/api/vehicles/{pk}", {"brand": "X", "model": "Y"}, format="json")
        assert r.status_code == 404 and r.json() == {"message": "ТЗ не знайдено або оновлення не вдалося"}
    foreign.refresh_from_db()
    assert foreign.brand == "Orig"
