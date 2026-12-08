"""Fake Mongo source for import/verify tests.

Contract pinned by these tests (the spec leaves it open):
  * `apps.crm.migration.loader.get_source(options)` returns the source; the commands call it, tests
    monkeypatch it. A source is a dict {collection_name: list[dict]} with Mongoose collection names
    users, clients, vehicles, employees, orders, payouts, servicetemplates (ObjectId `_id`s and FK ids).
  * `manage.py import_mongo [--skip-files] [--dry-run]` and `manage.py verify_mongo_import [--samples N]`.
  * Problems are reported to the command's stdout, mentioning the offending document's ObjectId hex.
  * verify failure -> CommandError (non-zero exit).
"""
import copy
import datetime as dt

from bson import ObjectId

T0 = dt.datetime(2023, 6, 1, 8, 30, 15, tzinfo=dt.timezone.utc)
T1 = dt.datetime(2023, 7, 2, 9, 0, 0, tzinfo=dt.timezone.utc)


def oid():
    return ObjectId()


def build_source():
    ids = {k: oid() for k in ("u1", "u2", "c1", "c2", "c3", "v1", "v2", "e1", "o1", "o2", "o3", "o4", "p1",
                              "t1", "orphan_v", "o_orphan")}
    ids["u2_dummy"] = oid()
    users = [
        {"_id": ids["u1"], "email": "Boss@Example.COM", "password": "$2b$10$" + "a" * 53,
         "companyName": "СТО Один", "phone": "+380500000001", "address": "Київ", "logo": "https://blob/x/logo.png",
         "createdAt": T0, "updatedAt": T1},
        {"_id": ids["u2"], "email": "second@example.com", "password": "$2a$10$" + "b" * 53,
         "companyName": "СТО Два", "createdAt": T0, "updatedAt": T0},
    ]
    clients = [
        {"_id": ids["c1"], "userId": ids["u1"], "name": "Клієнт 1", "phone": "+380501", "comment": "k",
         "visitAt": T1, "createdAt": T0, "updatedAt": T1},
        {"_id": ids["c2"], "userId": ids["u1"], "name": "Клієнт 2", "phone": "+380502", "comment": "",
         "createdAt": T0, "updatedAt": T0},
        {"_id": ids["c3"], "userId": ids["u2"], "name": "Клієнт 3", "phone": "+380503", "comment": "",
         "createdAt": T0, "updatedAt": T0},
    ]
    vehicles = [
        {"_id": ids["v1"], "userId": ids["u1"], "clientId": ids["c1"], "brand": "Honda", "model": "CB",
         "year": "2010", "mileage": 1000, "plate": "AA1", "vin": "V1", "shareToken": "a1" * 16,
         "createdAt": T0, "updatedAt": T0},
        {"_id": ids["v2"], "userId": ids["u2"], "clientId": ids["c3"], "brand": "BMW", "model": "R",
         "createdAt": T0, "updatedAt": T0},  # no shareToken, no mileage
        {"_id": ids["orphan_v"], "userId": ids["u1"], "clientId": oid(), "brand": "Ghost", "model": "G",
         "createdAt": T0, "updatedAt": T0},  # client missing -> skipped + reported
    ]
    employees = [
        {"_id": ids["e1"], "userId": ids["u1"], "name": "Майстер", "phone": "+380671", "role": "m",
         "commissionRate": 10, "createdAt": T0, "updatedAt": T0},
    ]
    orders = [
        {"_id": ids["o1"], "userId": ids["u1"], "clientId": ids["c1"], "vehicleId": ids["v1"], "mileage": 1200,
         "orderNumber": 17, "status": "archived",
         "works": [{"name": "Масло", "price": 300.456, "employeeId": ids["e1"], "payoutId": ids["p1"]},
                   {"name": "Невідомий", "price": 100, "employeeId": oid(), "payoutId": None}],
         "materials": [{"name": "Олива", "price": 99.99, "count": 2, "junk": "x", "_id": oid()}],
         "closedAt": "2023-06-10T10:00:00.000Z", "createdAt": T0, "updatedAt": T1},
        {"_id": ids["o2"], "userId": ids["u1"], "clientId": ids["c1"], "vehicleId": ids["v1"],
         "orderNumber": 18, "status": "completed", "works": [], "materials": [],
         "closedAt": "garbage-date", "createdAt": T1, "updatedAt": T1},
        {"_id": ids["o3"], "userId": ids["u2"], "clientId": ids["c3"], "vehicleId": ids["v2"], "orderNumber": 3,
         "status": "new", "works": [{"name": "W", "price": 50}], "materials": [], "closedAt": None,
         "createdAt": T0, "updatedAt": T0},
        {"_id": ids["o_orphan"], "userId": ids["u1"], "clientId": oid(), "vehicleId": ids["v1"], "orderNumber": 19,
         "status": "new", "works": [], "materials": [], "createdAt": T0, "updatedAt": T0},  # missing client
    ]
    payouts = [
        {"_id": ids["p1"], "userId": ids["u1"], "employeeId": ids["e1"], "totalAmount": 300.46,
         "totalCommission": 30, "commission": 10, "orders": [ids["o1"]], "createdAt": T1, "updatedAt": T1},
    ]
    templates = [
        {"_id": ids["t1"], "userId": ids["u1"], "works": [{"name": "A", "price": 1}],
         "materials": [{"name": "M", "price": 2}], "packages": [], "createdAt": T0, "updatedAt": T0},
    ]
    src = {"users": users, "clients": clients, "vehicles": vehicles, "employees": employees, "orders": orders,
           "payouts": payouts, "servicetemplates": templates}
    return src, ids


def clone(src):
    return copy.deepcopy(src)
