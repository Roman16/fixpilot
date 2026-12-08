"""Plan step 7 / AC 9: E13-E14."""
import datetime as dt
import json
import re

import pytest

from tests.contract.shapes import PUBLIC_HISTORY, check
from tests.factories import ClientFactory, EmployeeFactory, VehicleFactory, make_order

pytestmark = pytest.mark.django_db
HEX32 = re.compile(r"^[a-f0-9]{32}$")


def null_token(vehicle):
    type(vehicle).objects.filter(pk=vehicle.pk).update(share_token=None)
    vehicle.refresh_from_db()


def test_share_creates_token_when_missing(auth_client, user):
    v = VehicleFactory(client=ClientFactory(user=user))
    null_token(v)
    r = auth_client.post(f"/api/vehicles/{v.pk}/share")
    assert r.status_code == 200
    assert set(r.json()) == {"token"} and HEX32.match(r.json()["token"])
    v.refresh_from_db()
    assert v.share_token == r.json()["token"]


def test_share_reuses_existing_token(auth_client, user):
    v = VehicleFactory(client=ClientFactory(user=user))
    existing = v.share_token
    first = auth_client.post(f"/api/vehicles/{v.pk}/share").json()["token"]
    second = auth_client.post(f"/api/vehicles/{v.pk}/share").json()["token"]
    assert first == second == existing


def test_share_foreign_or_missing_vehicle_404(auth_client, other_user):
    foreign = VehicleFactory(client=ClientFactory(user=other_user))
    old = foreign.share_token
    for pk in (foreign.pk, 99999999):
        r = auth_client.post(f"/api/vehicles/{pk}/share")
        assert r.status_code == 404 and r.json() == {"message": "ТЗ не знайдено"}
    foreign.refresh_from_db()
    assert foreign.share_token == old


def make_history(user):
    client = ClientFactory(user=user, name="СекретнийКлієнт", phone="+380991234567")
    vehicle = VehicleFactory(client=client, brand="Kawasaki", model="Z900", year="2019", plate="KA0001AA",
                             vin="VIN900", mileage=15000)
    emp = EmployeeFactory(user=user, name="СекретнийМайстер", phone="+380671234567")
    t = dt.datetime(2024, 3, 1, tzinfo=dt.timezone.utc)
    old = make_order(user, client=client, vehicle=vehicle, status="completed", mileage=10000,
                     works=[("Масло", 300, emp), ("Фільтр", 100.5, emp)],
                     materials=[("Олива", 200, 2), ("Свічка", 50, 1.5)], created_at=t,
                     closed_at=t + dt.timedelta(days=1))
    new = make_order(user, client=client, vehicle=vehicle, status="archived", mileage=12000,
                     works=[("Гальма", 500, None)], created_at=t + dt.timedelta(days=30))
    make_order(user, client=client, vehicle=vehicle, status="new", works=[("Прихована", 1, None)])
    return vehicle, old, new


def test_public_endpoint_no_auth_shape_and_math(api_client, user):
    vehicle, old, new = make_history(user)
    r = api_client.get(f"/api/public/share/{vehicle.share_token}")
    assert r.status_code == 200
    body = r.json()
    check(body, PUBLIC_HISTORY)
    assert body["service"] == {"name": user.company_name, "phone": "", "address": "", "logo": ""}
    assert body["vehicle"] == {"brand": "Kawasaki", "model": "Z900", "year": "2019", "plate": "KA0001AA",
                               "vin": "VIN900", "mileage": 15000}
    # only completed/archived, newest first
    assert [o["id"] for o in body["orders"]] == [str(new.pk), str(old.pk)]
    o = body["orders"][1]
    assert o["mileage"] == 10000
    assert o["works"] == [{"name": "Масло", "price": 300}, {"name": "Фільтр", "price": 100.5}]
    assert o["materials"] == [{"name": "Олива", "count": 2, "price": 200},
                              {"name": "Свічка", "count": 1.5, "price": 50}]
    assert o["worksTotal"] == pytest.approx(400.5)
    assert o["materialsTotal"] == pytest.approx(2 * 200 + 1.5 * 50)
    assert o["date"].startswith("2024-03-02")  # closedAt wins over createdAt
    assert body["orders"][0]["date"].startswith("2024-03-31")  # no closedAt -> createdAt


def test_public_endpoint_exposes_no_client_or_employee_data(api_client, user):
    vehicle, *_ = make_history(user)
    text = json.dumps(api_client.get(f"/api/public/share/{vehicle.share_token}").json(), ensure_ascii=False)
    for secret in ("СекретнийКлієнт", "СекретнийМайстер", "+380991234567", "+380671234567", "owner@example.com"):
        assert secret not in text
    body = json.loads(text)
    flat_keys = set()

    def walk(x):
        if isinstance(x, dict):
            flat_keys.update(x); [walk(v) for v in x.values()]
        elif isinstance(x, list):
            [walk(v) for v in x]
    walk(body)
    assert not {"client", "clientId", "employee", "employeeId", "userId", "payoutId"} & flat_keys


def test_public_vehicle_without_orders(api_client, user):
    v = VehicleFactory(client=ClientFactory(user=user))
    r = api_client.get(f"/api/public/share/{v.share_token}")
    assert r.status_code == 200 and r.json()["orders"] == []


@pytest.mark.parametrize("token", ["zzz", "a" * 31, "a" * 33, "g" * 32, "a" * 32, "../../etc"])
def test_public_bad_or_unknown_token_404(api_client, token):
    r = api_client.get(f"/api/public/share/{token}")
    assert r.status_code == 404 and r.json() == {"message": "Не знайдено"}


def test_public_does_not_leak_other_users_orders(api_client, user, other_user):
    v = VehicleFactory(client=ClientFactory(user=user))
    make_order(other_user, status="completed", works=[("Чужа", 999, None)])
    assert api_client.get(f"/api/public/share/{v.share_token}").json()["orders"] == []
