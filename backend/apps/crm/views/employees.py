from collections import OrderedDict
from decimal import Decimal

from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.mixins import UserScopedMixin
from apps.common.utils import money, num
from apps.crm.models import Employee
from apps.crm.serializers import EmployeeSerializer, employee_dict, payout_dict
from apps.crm.services.payouts import rate_of, unpaid_works


def clean(data):
    rate = data.pop("commissionRate")
    data["commission_rate"] = None if rate is None else Decimal(str(rate))
    return data


def check_phone_free(user, phone, exclude_pk=None):
    if phone and Employee.objects.filter(user=user, phone=phone).exclude(pk=exclude_pk).exists():
        raise ValidationError("Працівник з таким номером телефону вже існує")


class EmployeeListView(UserScopedMixin, APIView):
    model = Employee

    def get(self, request):
        self.server_error_message = "Сталась помилка при отриманні працівників"
        qs = self.get_queryset().order_by("name", "id").prefetch_related("payouts__orders")
        data = []
        for e in qs:
            item = employee_dict(e)
            newest_first = sorted(e.payouts.all(), key=lambda p: (p.created_at, p.pk), reverse=True)
            item["payouts"] = [payout_dict(p) for p in newest_first]
            data.append(item)
        return Response({"data": data})

    def post(self, request):
        self.server_error_message = "Сталась помилка при створенні працівника"
        s = EmployeeSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        data = clean(dict(s.validated_data))
        check_phone_free(request.user, data["phone"])
        employee = Employee.objects.create(user=request.user, **data)
        return Response({"message": "Працівник створений успішно", "data": employee_dict(employee)},
                        status=status.HTTP_201_CREATED)


class EmployeeDetailView(UserScopedMixin, APIView):
    model = Employee

    def patch(self, request, pk):
        self.not_found_message = "Працівника не знайдено або оновлення не вдалося"
        employee = self.get_owned(pk)
        s = EmployeeSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        data = clean(dict(s.validated_data))
        check_phone_free(request.user, data["phone"], exclude_pk=employee.pk)
        for key, value in data.items():
            setattr(employee, key, value)
        employee.save()
        return Response(employee_dict(employee))

    def delete(self, request, pk):
        self.not_found_message = "Працівника не знайдено або вже видалено"
        employee = self.get_owned(pk)
        data = employee_dict(employee)
        employee.delete()  # works.employee and payouts.employee are SET_NULL
        return Response({"message": "Працівник успішно видалений", "data": data})


class EmployeeBalanceView(APIView):
    server_error_message = "Сталась помилка при отриманні балансів працівників"

    def get(self, request):
        groups = OrderedDict()
        for w in unpaid_works(request.user):
            groups.setdefault(w.employee_id, []).append(w)
        result = []
        for works in groups.values():
            employee = works[0].employee
            rate = rate_of(employee)
            items = []
            for w in works:
                v = w.order.vehicle
                items.append({
                    "orderId": str(w.order_id), "work": w.name, "price": num(w.price),
                    "commission": num(money(w.price * rate / 100)),
                    "vehicle": {"id": str(v.pk) if v else "", "brand": v.brand if v else "",
                                "model": v.model if v else "", "plate": v.plate if v else ""},
                })
            total = sum(w.price for w in works)
            result.append({
                "id": str(employee.pk),
                "employee": {"id": str(employee.pk), "name": employee.name,
                             "commissionRate": num(employee.commission_rate)},
                "totalAmount": num(total), "totalCommission": num(money(total * rate / 100)), "works": items,
            })
        result.sort(key=lambda r: r["employee"]["name"])
        return Response(result)
