"""Hand-written response shapes, taken from the API table in specs/001-django-backend-migration/spec.md.

A spec is a python type, a tuple of types, a dict (exact key set; a key ending in "?" is optional),
a one-element list [spec] (list of), or one of the helpers below.
All ids are strings (spec: IDs).
"""
from decimal import Decimal

NONE = type(None)
NUM = "num"  # JSON number (int/float, not bool)
NUM_OR_NONE = "num?"
STR_OR_NONE = (str, NONE)
INT_OR_NONE = "int?"


def _is_num(v):
    return isinstance(v, (int, float, Decimal)) and not isinstance(v, bool)


def check(value, spec, path="$"):
    if spec == NUM:
        assert _is_num(value), f"{path}: expected JSON number, got {value!r}"
    elif spec == NUM_OR_NONE:
        assert value is None or _is_num(value), f"{path}: expected number|null, got {value!r}"
    elif spec == INT_OR_NONE:
        assert value is None or (isinstance(value, int) and not isinstance(value, bool)), \
            f"{path}: expected int|null, got {value!r}"
    elif isinstance(spec, dict):
        assert isinstance(value, dict), f"{path}: expected object, got {value!r}"
        required = {k for k in spec if not k.endswith("?")}
        optional = {k[:-1] for k in spec if k.endswith("?")}
        keys = set(value)
        assert required <= keys, f"{path}: missing keys {sorted(required - keys)}"
        assert keys <= required | optional, f"{path}: unexpected keys {sorted(keys - required - optional)}"
        for k, sub in spec.items():
            name = k.rstrip("?")
            if name in value:
                check(value[name], sub, f"{path}.{name}")
    elif isinstance(spec, list):
        assert isinstance(value, list), f"{path}: expected list, got {value!r}"
        for i, item in enumerate(value):
            check(item, spec[0], f"{path}[{i}]")
    elif isinstance(spec, tuple):
        assert isinstance(value, spec) and not (isinstance(value, bool) and bool not in spec), \
            f"{path}: expected {spec}, got {value!r}"
    else:
        assert isinstance(value, spec) and not (isinstance(value, bool) and spec is not bool), \
            f"{path}: expected {spec}, got {value!r}"


PAGINATION = {"total": int, "page": int, "limit": int, "pages": int}

CLIENT = {"id": str, "name": str, "phone": str, "comment": str, "visitAt": STR_OR_NONE,
          "createdAt": str, "updatedAt": str}
VEHICLE_BRIEF = {"id": str, "brand": str, "model": str, "plate": str, "year": str, "vin": str,
                 "mileage": INT_OR_NONE}
CLIENT_LIST_ITEM = {**CLIENT, "vehicles": [VEHICLE_BRIEF], "debt": NUM}
VEHICLE = {"id": str, "userId": str, "clientId": str, "brand": str, "model": str, "year": str,
           "mileage": INT_OR_NONE, "plate": str, "vin": str, "shareToken": STR_OR_NONE,
           "createdAt": str, "updatedAt": str}
CLIENT_WITH_VEHICLES = {**CLIENT, "vehicles": [VEHICLE]}

WORK = {"name": str, "price": NUM, "employeeId": STR_OR_NONE, "payoutId": STR_OR_NONE}
MATERIAL = {"name": str, "price": NUM, "count": NUM}
PAYMENT_ITEM = {"id": str, "amount": NUM, "method": str, "createdAt": str}
ORDER = {"id": str, "userId": str, "clientId": STR_OR_NONE, "vehicleId": STR_OR_NONE,
         "mileage": NUM_OR_NONE, "orderNumber": int, "status": str, "works": [WORK],
         "materials": [MATERIAL], "closedAt": STR_OR_NONE, "createdAt": str, "updatedAt": str,
         "total": NUM, "paid": NUM, "paymentStatus": str, "payments": [PAYMENT_ITEM]}
ORDER_WITH_REFS = {**ORDER, "client": CLIENT, "vehicle": VEHICLE}
# PATCH response is "Order"; embedding client/vehicle is allowed but not required.
ORDER_PATCH = {**ORDER, "client?": CLIENT, "vehicle?": VEHICLE}

PAYOUT = {"id": str, "employeeId": STR_OR_NONE, "totalAmount": NUM, "totalCommission": NUM,
          "commission": NUM, "orders": [str], "createdAt": str}
EMPLOYEE_BASE = {"id": str, "name": str, "phone": str, "role": str, "commissionRate": NUM_OR_NONE,
                 "createdAt": str, "updatedAt": str}
EMPLOYEE_LIST_ITEM = {**EMPLOYEE_BASE, "payouts": [PAYOUT]}
EMPLOYEE = {**EMPLOYEE_BASE, "payouts?": [PAYOUT]}

BALANCE_ITEM = {
    "id": str,
    "employee": {"id": str, "name": str, "commissionRate": NUM_OR_NONE},
    "totalAmount": NUM, "totalCommission": NUM,
    "works": [{"orderId": str, "work": str, "price": NUM, "commission": NUM,
               "vehicle": {"id": str, "brand": str, "model": str, "plate": str}}],
}

TEMPLATE = {"id": str, "works": list, "materials": list, "packages": list,
            "createdAt": str, "updatedAt": str}
TEMPLATE_EMPTY = {"works": list, "materials": list, "packages": list}

PROFILE = {"id": str, "companyName": str, "email": str, "phone": str, "address": str, "logo": str}

PUBLIC_HISTORY = {
    "service": {"name": str, "phone": str, "address": str, "logo": str},
    "vehicle": {"brand": str, "model": str, "year": str, "plate": str, "vin": str, "mileage": INT_OR_NONE},
    "orders": [{
        "id": str, "date": STR_OR_NONE, "mileage": NUM_OR_NONE,
        "works": [{"name": str, "price": NUM}],
        "materials": [{"name": str, "count": NUM, "price": NUM}],
        "worksTotal": NUM, "materialsTotal": NUM,
    }],
}
