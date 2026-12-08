"""Pure Mongo-document -> model-kwargs transforms (no DB access). Problems are appended to `report`
(a list of strings that always mention the document's ObjectId hex)."""
import datetime as dt
from decimal import ROUND_HALF_UP, Decimal

from django.utils.dateparse import parse_datetime

STATUSES = {"new", "completed", "archived"}
MATERIAL_KEYS = {"name", "price", "count"}
IGNORED_KEYS = {"_id", "__v"}


def oid(value):
    return None if value is None else str(value)


def aware(value):
    if value is None:
        return None
    if isinstance(value, str):
        value = parse_datetime(value)
        if value is None:
            return None
    if isinstance(value, dt.datetime):
        return value if value.tzinfo else value.replace(tzinfo=dt.timezone.utc)
    return None


def money(value):
    try:
        return Decimal(str(value if value is not None else 0)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except Exception:  # noqa: BLE001 - junk values count as 0
        return Decimal("0.00")


def _timestamps(doc):
    created = aware(doc.get("createdAt"))
    updated = aware(doc.get("updatedAt")) or created
    out = {}
    if created:
        out["created_at"] = created
    if updated:
        out["updated_at"] = updated
    return out


def _int_or_none(value):
    try:
        return None if value is None else int(float(value))
    except (TypeError, ValueError):
        return None


def user_fields(doc, report):
    password = doc.get("password") or ""
    return {"mongo_id": oid(doc["_id"]), "email": str(doc.get("email", "")).strip().lower(),
            "password": "bcrypt$" + password if password.startswith("$2") else "!",
            "company_name": doc.get("companyName") or "", "phone": doc.get("phone") or "",
            "address": doc.get("address") or "", "logo": doc.get("logo") or None,
            "date_joined": aware(doc.get("createdAt")) or dt.datetime.now(dt.timezone.utc),
            "is_active": True}


def client_fields(doc, report):
    return {"mongo_id": oid(doc["_id"]), "name": doc.get("name") or "", "phone": doc.get("phone") or "",
            "comment": doc.get("comment") or "", "visit_at": aware(doc.get("visitAt")), **_timestamps(doc)}


def vehicle_fields(doc, report):
    return {"mongo_id": oid(doc["_id"]), "brand": doc.get("brand") or "", "model": doc.get("model") or "",
            "year": str(doc.get("year") or ""), "mileage": _int_or_none(doc.get("mileage")),
            "plate": doc.get("plate") or "", "vin": doc.get("vin") or "",
            "share_token": doc.get("shareToken") or None, **_timestamps(doc)}


def employee_fields(doc, report):
    rate = doc.get("commissionRate")
    return {"mongo_id": oid(doc["_id"]), "name": doc.get("name") or "", "phone": doc.get("phone") or "",
            "role": doc.get("role") or "", "commission_rate": None if rate is None else money(rate),
            **_timestamps(doc)}


def order_fields(doc, report):
    status = doc.get("status") or "new"
    if status not in STATUSES:
        report.append(f"order {oid(doc['_id'])}: unknown status {status!r}, set to 'new'")
        status = "new"
    closed_raw = doc.get("closedAt")
    closed = aware(closed_raw)
    if closed_raw not in (None, "") and closed is None:
        report.append(f"order {oid(doc['_id'])}: unparseable closedAt {closed_raw!r}, set to null")
    return {"mongo_id": oid(doc["_id"]), "mileage": _int_or_none(doc.get("mileage")),
            "order_number": _int_or_none(doc.get("orderNumber")) or 0, "status": status, "closed_at": closed,
            **_timestamps(doc)}


def work_fields(work, position):
    return {"position": position, "name": work.get("name") or "", "price": money(work.get("price"))}


def material_fields(material, position, order_id, report):
    extra = sorted(set(material) - MATERIAL_KEYS - IGNORED_KEYS)
    if extra:
        report.append(f"order {order_id}: material {position} has unknown keys {extra}, dropped")
    count = material.get("count")
    return {"position": position, "name": material.get("name") or "", "price": money(material.get("price")),
            "count": Decimal(str(1 if count is None else count)).quantize(Decimal("0.001"))}


def payout_fields(doc, report):
    rate = doc.get("commission")
    return {"mongo_id": oid(doc["_id"]), "total_amount": money(doc.get("totalAmount")),
            "total_commission": money(doc.get("totalCommission")),
            "commission": money(rate) if rate is not None else Decimal("0.00"), **_timestamps(doc)}


def template_fields(doc, report):
    return {"mongo_id": oid(doc["_id"]), "works": doc.get("works") or [], "materials": doc.get("materials") or [],
            "packages": doc.get("packages") or [], **_timestamps(doc)}
