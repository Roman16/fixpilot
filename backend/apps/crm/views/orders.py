from django.db.models import Exists, F, OuterRef, Q
from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.mixins import UserScopedMixin
from apps.common.pagination import paginate
from apps.crm.filters import apply_range, parse_date_range, parse_statuses
from apps.crm.models import Employee, Order, OrderWork
from apps.crm.serializers import OrderCreateSerializer, OrderUpdateSerializer, PaymentInSerializer, order_dict
from apps.crm.services.orders import create_order, duplicate_order, update_order
from apps.crm.services.payments import (PAID, PARTIAL, PAYMENT_STATUSES, UNPAID, add_payment, order_paid_expr,
                                        order_total_expr)


def parse_payment_statuses(params):
    raw = params.get("payment", "").strip()
    if not raw:
        return set()
    values = {v.strip() for v in raw.split(",") if v.strip()}
    if not values <= PAYMENT_STATUSES:
        raise ValidationError("Некоректний статус оплати")
    return values


class OrderListView(UserScopedMixin, APIView):
    model = Order

    def get_queryset(self):
        return (super().get_queryset().select_related("client", "vehicle")
                .prefetch_related("works", "materials", "payments"))

    def get(self, request):
        self.server_error_message = "Сталась помилка при отриманні замовлень"
        qs = self.get_queryset().filter(client__isnull=False, vehicle__isnull=False)
        vehicle_id = request.query_params.get("vehicleId")
        if vehicle_id:
            qs = qs.filter(vehicle_id=int(vehicle_id)) if vehicle_id.isdigit() else qs.none()
        params = request.query_params
        statuses = parse_statuses(params)
        if statuses:
            qs = qs.filter(status__in=statuses)
        qs = apply_range(qs, "created_at", parse_date_range(params, "dateFrom", "dateTo"))
        payment = parse_payment_statuses(params)
        if payment:
            qs = qs.annotate(_total=order_total_expr(), _paid=order_paid_expr())
            cond = Q()
            if PAID in payment:
                cond |= Q(_paid__gte=F("_total"))
            if PARTIAL in payment:
                cond |= Q(_paid__gt=0, _paid__lt=F("_total"))
            if UNPAID in payment:
                cond |= Q(_paid=0, _total__gt=0)
            qs = qs.filter(cond)
        employee_id = params.get("employeeId", "").strip()
        if employee_id:
            if not (employee_id.isascii() and employee_id.isdigit()) or not Employee.objects.filter(
                    user=request.user, pk=int(employee_id)).exists():
                raise ValidationError("Працівника не знайдено")
            qs = qs.filter(Exists(OrderWork.objects.filter(order=OuterRef("pk"), employee_id=int(employee_id))))
        search = request.query_params.get("search", "").strip()
        if search:
            qs = qs.filter(Q(client__name__icontains=search) | Q(client__phone__icontains=search)
                           | Q(vehicle__brand__icontains=search) | Q(vehicle__model__icontains=search)
                           | Q(vehicle__plate__icontains=search))
        return paginate(request, qs.order_by("-created_at", "-id"), lambda o: order_dict(o, refs=True))

    def post(self, request):
        self.server_error_message = "Сталась помилка при створенні замовлення"
        s = OrderCreateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        order = create_order(request.user, s.validated_data)
        order = self.get_queryset().get(pk=order.pk)
        return Response({"message": "Замовлення створено успішно", "data": order_dict(order, refs=True)},
                        status=status.HTTP_201_CREATED)


class OrderDetailView(UserScopedMixin, APIView):
    model = Order

    def patch(self, request, pk):
        self.server_error_message = "Сталась помилка при оновленні замовлення"
        self.not_found_message = "Замовлення не знайдено або оновлення не вдалося"
        order = self.get_owned(pk)
        s = OrderUpdateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        update_order(request.user, order, s.validated_data)
        return Response(order_dict(self.get_owned(pk, self.model.objects.filter(user=request.user)
                                                  .prefetch_related("works", "materials", "payments"))))

    def delete(self, request, pk):
        self.server_error_message = "Сталась помилка при видаленні замовлення"
        self.not_found_message = "Замовлення не знайдено або вже видалено"
        self.get_owned(pk).delete()
        return Response({"message": "Замовлення успішно видалене"})


def _fresh(request, pk):
    return Order.objects.filter(user=request.user).select_related("client", "vehicle") \
        .prefetch_related("works", "materials", "payments").get(pk=pk)


class OrderDuplicateView(UserScopedMixin, APIView):
    model = Order

    def post(self, request, pk):
        self.server_error_message = "Сталась помилка при дублюванні замовлення"
        self.not_found_message = "Замовлення не знайдено"
        source = self.get_owned(pk, self.get_queryset().prefetch_related("works", "materials"))
        order = duplicate_order(request.user, source)
        return Response({"message": "Замовлення продубльовано", "data": order_dict(_fresh(request, order.pk), refs=True)},
                        status=status.HTTP_201_CREATED)


class OrderPaymentListView(UserScopedMixin, APIView):
    model = Order

    def post(self, request, pk):
        self.server_error_message = "Сталась помилка при внесенні оплати"
        self.not_found_message = "Замовлення не знайдено"
        order = self.get_owned(pk)
        s = PaymentInSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        add_payment(order, s.validated_data["amount"], s.validated_data["method"])
        return Response({"message": "Оплату внесено", "data": order_dict(_fresh(request, order.pk), refs=True)},
                        status=status.HTTP_201_CREATED)


class OrderPaymentDetailView(UserScopedMixin, APIView):
    model = Order

    def delete(self, request, pk, payment_pk):
        self.server_error_message = "Сталась помилка при видаленні оплати"
        self.not_found_message = "Замовлення не знайдено"
        order = self.get_owned(pk)
        if not payment_pk.isdigit() or not order.payments.filter(pk=int(payment_pk)).exists():
            raise NotFound("Оплату не знайдено")
        order.payments.filter(pk=int(payment_pk)).delete()
        return Response({"message": "Оплату видалено", "data": order_dict(_fresh(request, order.pk), refs=True)})
