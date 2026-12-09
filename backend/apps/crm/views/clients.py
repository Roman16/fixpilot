from datetime import timedelta

from django.db import transaction
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.mixins import UserScopedMixin
from apps.common.pagination import paginate
from apps.crm.filters import apply_range, day_start, parse_date_range
from apps.crm.models import Client, Order, Vehicle
from apps.crm.services.payments import client_debts
from apps.common.utils import num
from apps.crm.serializers import (ClientSerializer, VehicleSerializer, client_dict, vehicle_brief, vehicle_dict)


def check_phone_free(user, phone, exclude_pk=None):
    if phone and Client.objects.filter(user=user, phone=phone).exclude(pk=exclude_pk).exists():
        raise ValidationError("Клієнт з таким номером телефону вже існує")


class ClientListView(UserScopedMixin, APIView):
    model = Client
    server_error_message = "Сталась помилка при роботі з клієнтами"

    def get(self, request):
        qs = self.get_queryset().prefetch_related("vehicles").order_by("-created_at", "-id")
        search = request.query_params.get("search", "").strip()
        if search:
            qs = qs.filter(Q(name__icontains=search) | Q(phone__icontains=search))
        params = request.query_params
        bounds = parse_date_range(params, "visitFrom", "visitTo")
        qs = apply_range(qs, "visit_at", bounds)  # NULL visit_at never matches a bound
        no_visit = params.get("noVisitDays", "").strip()
        if no_visit:
            if not (no_visit.isascii() and no_visit.isdigit()) or not 1 <= int(no_visit) <= 3650:
                raise ValidationError("Некоректна кількість днів")
            cutoff = day_start(timezone.localdate() - timedelta(days=int(no_visit) - 1))
            qs = qs.filter(Q(visit_at__isnull=True) | Q(visit_at__lt=cutoff))
        in_progress = params.get("inProgress", "").strip()
        if in_progress not in ("", "true", "false"):
            raise ValidationError("Некоректне значення фільтра")
        if in_progress == "true":
            qs = qs.filter(Exists(Order.objects.filter(
                user=request.user, client=OuterRef("pk"), status=Order.NEW, vehicle__isnull=False)))
        has_debt = params.get("hasDebt", "").strip()
        if has_debt not in ("", "true", "false"):
            raise ValidationError("Некоректне значення фільтра")
        debts = client_debts(request.user)
        if has_debt == "true":
            qs = qs.filter(pk__in=list(debts))
        return paginate(request, qs, lambda c: {
            **client_dict(c), "vehicles": [vehicle_brief(v) for v in c.vehicles.all()],
            "debt": num(debts.get(c.pk, 0))})

    def post(self, request):
        body = request.data if isinstance(request.data, dict) else {}
        s = ClientSerializer(data=body)
        s.is_valid(raise_exception=True)
        raw_vehicles = body.get("vehicles") or []
        if not isinstance(raw_vehicles, list):
            raise ValidationError("Некоректний список транспортних засобів")
        vehicles = []
        if raw_vehicles and isinstance(raw_vehicles[0], dict) and raw_vehicles[0].get("brand"):
            vs = VehicleSerializer(data=raw_vehicles, many=True)
            vs.is_valid(raise_exception=True)
            vehicles = vs.validated_data
        check_phone_free(request.user, s.validated_data["phone"])
        with transaction.atomic():
            client = Client.objects.create(user=request.user, **s.validated_data)
            created = [Vehicle.objects.create(user=request.user, client=client, **v) for v in vehicles]
        return Response({"message": "Клієнт створений успішно",
                         "data": {**client_dict(client), "vehicles": [vehicle_dict(v) for v in created]}},
                        status=status.HTTP_201_CREATED)


class ClientDetailView(UserScopedMixin, APIView):
    model = Client
    server_error_message = "Сталась помилка при роботі з клієнтом"

    def patch(self, request, pk):
        self.not_found_message = "Клієнта не знайдено або оновлення не вдалося"
        client = self.get_owned(pk)
        s = ClientSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        check_phone_free(request.user, s.validated_data["phone"], exclude_pk=client.pk)
        for key, value in s.validated_data.items():
            setattr(client, key, value)
        client.save()
        return Response(client_dict(client))

    def delete(self, request, pk):
        self.not_found_message = "Клієнта не знайдено або вже видалено"
        self.get_owned(pk).delete()
        return Response({"message": "Клієнт успішно видалений"})


class ClientVehicleListView(UserScopedMixin, APIView):
    model = Client
    not_found_message = "Клієнта не знайдено"
    server_error_message = "Сталась помилка при створенні ТЗ"

    def post(self, request, pk):
        client = self.get_owned(pk)
        s = VehicleSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        vehicle = Vehicle.objects.create(user=request.user, client=client, **s.validated_data)
        return Response({"message": "Транспортний засіб створений успішно", "data": vehicle_dict(vehicle)},
                        status=status.HTTP_201_CREATED)


class ClientVehicleDetailView(UserScopedMixin, APIView):
    model = Vehicle
    not_found_message = "ТЗ не знайдено або вже видалено"
    server_error_message = "Сталась помилка при видаленні ТЗ"

    def delete(self, request, pk, vehicle_pk):
        qs = self.get_queryset().filter(client_id=pk) if str(pk).isdigit() else self.model.objects.none()
        self.get_owned(vehicle_pk, qs).delete()
        return Response({"message": "ТЗ успішно видалений"})
