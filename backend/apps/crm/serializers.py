"""Output helpers (model -> API dict, camelCase, string ids, JSON numbers) and input serializers."""
from rest_framework import serializers

from apps.common.fields import IdField, sid
from apps.common.utils import iso, num
from apps.crm.services.payments import order_paid, order_total, payment_status


# ---------------- output
def client_dict(c):
    return {"id": sid(c.pk), "name": c.name, "phone": c.phone, "comment": c.comment, "visitAt": iso(c.visit_at),
            "createdAt": iso(c.created_at), "updatedAt": iso(c.updated_at)}


def vehicle_dict(v):
    return {"id": sid(v.pk), "userId": sid(v.user_id), "clientId": sid(v.client_id), "brand": v.brand,
            "model": v.model, "year": v.year, "mileage": v.mileage, "plate": v.plate, "vin": v.vin,
            "shareToken": v.share_token, "createdAt": iso(v.created_at), "updatedAt": iso(v.updated_at)}


def vehicle_brief(v):
    return {"id": sid(v.pk), "brand": v.brand, "model": v.model, "plate": v.plate, "year": v.year, "vin": v.vin,
            "mileage": v.mileage}


def order_dict(o, refs=False):
    data = {
        "id": sid(o.pk), "userId": sid(o.user_id), "clientId": sid(o.client_id), "vehicleId": sid(o.vehicle_id),
        "mileage": o.mileage, "orderNumber": o.order_number, "status": o.status,
        "works": [{"name": w.name, "price": num(w.price), "employeeId": sid(w.employee_id),
                   "payoutId": sid(w.payout_id)} for w in o.works.all()],
        "materials": [{"name": m.name, "price": num(m.price), "count": num(m.count)} for m in o.materials.all()],
        "closedAt": iso(o.closed_at), "createdAt": iso(o.created_at), "updatedAt": iso(o.updated_at),
    }
    total, paid = order_total(o), order_paid(o)
    data.update({
        "total": num(total), "paid": num(paid), "paymentStatus": payment_status(total, paid),
        "payments": [{"id": sid(p.pk), "amount": num(p.amount), "method": p.method, "createdAt": iso(p.created_at)}
                     for p in o.payments.all()],
    })
    if refs:
        data["client"] = client_dict(o.client)
        data["vehicle"] = vehicle_dict(o.vehicle)
    return data


def payout_dict(p):
    return {"id": sid(p.pk), "employeeId": sid(p.employee_id), "totalAmount": num(p.total_amount),
            "totalCommission": num(p.total_commission), "commission": num(p.commission),
            "orders": [sid(o.pk) for o in p.orders.all()], "createdAt": iso(p.created_at)}


def employee_dict(e, payouts=False):
    data = {"id": sid(e.pk), "name": e.name, "phone": e.phone, "role": e.role,
            "commissionRate": num(e.commission_rate), "createdAt": iso(e.created_at),
            "updatedAt": iso(e.updated_at)}
    if payouts:
        data["payouts"] = [payout_dict(p) for p in e.payouts.all()]
    return data


def template_dict(t):
    return {"id": sid(t.pk), "works": t.works, "materials": t.materials, "packages": t.packages,
            "createdAt": iso(t.created_at), "updatedAt": iso(t.updated_at)}


# ---------------- input
class ClientSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    phone = serializers.CharField(max_length=50, required=False, allow_blank=True, default="")
    comment = serializers.CharField(required=False, allow_blank=True, default="")


class VehicleSerializer(serializers.Serializer):
    brand = serializers.CharField(max_length=100)
    model = serializers.CharField(max_length=100)
    year = serializers.CharField(max_length=10, required=False, allow_blank=True, default="")
    mileage = serializers.IntegerField(required=False, allow_null=True, min_value=0, default=None)
    plate = serializers.CharField(max_length=30, required=False, allow_blank=True, default="")
    vin = serializers.CharField(max_length=50, required=False, allow_blank=True, default="")


class EmployeeSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255)
    phone = serializers.CharField(max_length=50, required=False, allow_blank=True, default="")
    role = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    commissionRate = serializers.FloatField(required=False, allow_null=True, min_value=0, max_value=100,
                                            default=None)


def _drop_blank_rows(rows):
    """The form always sends one blank row per list (e.g. `{}` or `{count: null, price: null}`): skip those."""
    return [r for r in rows if (r.get("name") or "").strip() or r.get("price")]


class WorkInSerializer(serializers.Serializer):
    name = serializers.CharField(required=False, allow_blank=True, trim_whitespace=False, max_length=500,
                                 default="")
    price = serializers.FloatField(required=False, allow_null=True, default=0)
    employeeId = IdField(required=False, allow_null=True, default=None)

    def to_internal_value(self, data):
        # the employee is optional: the form sends "" when none is chosen, which means "no employee"
        if isinstance(data, dict) and isinstance(data.get("employeeId"), str) and not data["employeeId"].strip():
            data = {**data, "employeeId": None}
        out = super().to_internal_value(data)
        out["price"] = out["price"] or 0
        return out


class MaterialInSerializer(serializers.Serializer):
    name = serializers.CharField(required=False, allow_blank=True, trim_whitespace=False, max_length=500,
                                 default="")
    price = serializers.FloatField(required=False, allow_null=True, default=0)
    count = serializers.FloatField(required=False, allow_null=True, default=1)

    def to_internal_value(self, data):
        out = super().to_internal_value(data)
        out["price"] = out["price"] or 0
        out["count"] = 1 if out["count"] is None else out["count"]
        return out


class OrderCreateSerializer(serializers.Serializer):
    clientId = IdField()
    vehicleId = IdField()
    mileage = serializers.IntegerField(required=False, allow_null=True, default=None)
    works = WorkInSerializer(many=True, required=False, default=list)
    materials = MaterialInSerializer(many=True, required=False, default=list)

    def validate_works(self, value):
        return _drop_blank_rows(value)

    def validate_materials(self, value):
        return _drop_blank_rows(value)


class OrderUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["new", "completed", "archived"], required=False)
    mileage = serializers.IntegerField(required=False, allow_null=True)
    closedAt = serializers.DateTimeField(required=False, allow_null=True)
    works = WorkInSerializer(many=True, required=False)
    materials = MaterialInSerializer(many=True, required=False)

    def validate_works(self, value):
        return _drop_blank_rows(value)

    def validate_materials(self, value):
        return _drop_blank_rows(value)


class _TplWork(serializers.Serializer):
    name = serializers.CharField(allow_blank=True, trim_whitespace=False)
    price = serializers.FloatField(required=False)


class _TplMaterial(serializers.Serializer):
    name = serializers.CharField(allow_blank=True, trim_whitespace=False)
    price = serializers.FloatField(required=False)
    count = serializers.FloatField(required=False)


class _TplPackage(serializers.Serializer):
    name = serializers.CharField(allow_blank=True, trim_whitespace=False)
    works = _TplWork(many=True)
    materials = _TplMaterial(many=True)


class ServiceTemplateSerializer(serializers.Serializer):
    works = _TplWork(many=True)
    materials = _TplMaterial(many=True)
    packages = _TplPackage(many=True)


class PaymentInSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    method = serializers.ChoiceField(choices=["cash", "card", "transfer"], default="cash")
