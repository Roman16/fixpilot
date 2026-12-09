from django.db import transaction
from django.db.models import Max
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.accounts.models import User
from apps.common.utils import money
from apps.crm.defaults import default_template
from apps.crm.models import Client, Employee, Order, OrderMaterial, OrderWork, ServiceTemplate, Vehicle


def _check_employees(user, works):
    ids = {w["employeeId"] for w in works if w.get("employeeId") is not None}
    if ids and Employee.objects.filter(user=user, pk__in=ids).count() != len(ids):
        raise ValidationError("Працівника не знайдено")


def _save_lines(order, works, materials):
    OrderWork.objects.bulk_create([
        OrderWork(order=order, position=i, name=w["name"], price=money(w["price"]), employee_id=w.get("employeeId"))
        for i, w in enumerate(works)])
    OrderMaterial.objects.bulk_create([
        OrderMaterial(order=order, position=i, name=m["name"], price=money(m["price"]), count=m["count"])
        for i, m in enumerate(materials)])


def _append_work_names_to_template(user, works):
    template = ServiceTemplate.objects.filter(user=user).first()
    if template is None:
        template = ServiceTemplate(user=user, **default_template())
    known = {w.get("name") for w in template.works}
    for w in works:
        name = w["name"].strip()
        if name and name not in known:
            known.add(name)
            template.works.append({"name": name, "price": w["price"]})
    template.save()


def create_order(user, data):
    """All side effects of POST /orders in one transaction."""
    try:
        client = Client.objects.get(user=user, pk=data["clientId"])
        vehicle = Vehicle.objects.get(user=user, pk=data["vehicleId"])
    except (Client.DoesNotExist, Vehicle.DoesNotExist):
        raise ValidationError("Клієнта або ТЗ не знайдено")
    _check_employees(user, data["works"])

    with transaction.atomic():
        User.objects.select_for_update().get(pk=user.pk)  # serialises numbering per user
        last = Order.objects.filter(user=user).aggregate(m=Max("order_number"))["m"] or 0
        order = Order.objects.create(user=user, client=client, vehicle=vehicle, mileage=data["mileage"],
                                     order_number=last + 1, status=Order.NEW)
        _save_lines(order, data["works"], data["materials"])
        client.visit_at = timezone.now()
        client.save(update_fields=["visit_at", "updated_at"])
        mileage = data["mileage"]
        if mileage is not None and (vehicle.mileage is None or mileage > vehicle.mileage):
            vehicle.mileage = mileage
            vehicle.save(update_fields=["mileage", "updated_at"])
        _append_work_names_to_template(user, data["works"])
    return order


def update_order(user, order, data):
    _check_employees(user, data.get("works", []))
    with transaction.atomic():
        for key, attr in (("status", "status"), ("mileage", "mileage"), ("closedAt", "closed_at")):
            if key in data:
                setattr(order, attr, data[key])
        if order.status == Order.COMPLETED and order.closed_at is None:
            order.closed_at = timezone.now()
        order.save()
        if "works" in data:
            order.works.all().delete()
            _save_lines(order, data["works"], [])
        if "materials" in data:
            order.materials.all().delete()
            _save_lines(order, [], data["materials"])
    return order


def duplicate_order(user, source):
    """A new order (next number, status "new", no payments/payouts) with the same client, vehicle, works and materials."""
    data = {
        "clientId": source.client_id, "vehicleId": source.vehicle_id, "mileage": None,
        "works": [{"name": w.name, "price": float(w.price), "employeeId": w.employee_id} for w in source.works.all()],
        "materials": [{"name": m.name, "price": float(m.price), "count": float(m.count)} for m in source.materials.all()],
    }
    if source.client_id is None or source.vehicle_id is None:
        raise ValidationError("Клієнта або ТЗ не знайдено")
    return create_order(user, data)
