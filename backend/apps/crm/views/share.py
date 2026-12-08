import re

from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.views import file_url
from apps.common.mixins import PublicAPIView, UserScopedMixin
from apps.common.utils import iso, num
from apps.crm.models import Order, Vehicle, generate_share_token

TOKEN_RE = re.compile(r"^[a-f0-9]{32}$")


class VehicleShareView(UserScopedMixin, APIView):
    model = Vehicle
    not_found_message = "ТЗ не знайдено"
    server_error_message = "Сталась помилка при створенні посилання"

    def post(self, request, pk):
        vehicle = self.get_owned(pk)
        if not vehicle.share_token:
            vehicle.share_token = generate_share_token()
            vehicle.save(update_fields=["share_token", "updated_at"])
        return Response({"token": vehicle.share_token})


class PublicShareView(PublicAPIView):
    server_error_message = "Сталась помилка"

    def get(self, request, token):
        if not TOKEN_RE.match(token):
            raise NotFound("Не знайдено")
        vehicle = Vehicle.objects.select_related("user").filter(share_token=token).first()
        if vehicle is None:
            raise NotFound("Не знайдено")
        owner = vehicle.user
        orders = (Order.objects.filter(vehicle=vehicle, user=owner, status__in=[Order.COMPLETED, Order.ARCHIVED])
                  .prefetch_related("works", "materials").order_by("-created_at", "-id"))
        result = []
        for o in orders:
            works = [{"name": w.name, "price": num(w.price)} for w in o.works.all() if w.name]
            materials = [{"name": m.name, "count": num(m.count), "price": num(m.price)}
                         for m in o.materials.all() if m.name]
            result.append({
                "id": str(o.pk), "date": iso(o.closed_at or o.created_at), "mileage": o.mileage,
                "works": works, "materials": materials,
                "worksTotal": sum(w["price"] for w in works),
                "materialsTotal": sum(m["price"] * m["count"] for m in materials),
            })
        return Response({
            "service": {"name": owner.company_name, "phone": owner.phone, "address": owner.address,
                        "logo": file_url(request, owner.logo)},
            "vehicle": {"brand": vehicle.brand, "model": vehicle.model, "year": vehicle.year,
                        "plate": vehicle.plate, "vin": vehicle.vin, "mileage": vehicle.mileage},
            "orders": result,
        })
