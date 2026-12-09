"""Report queries. Each returns `(headers, rows)`; dates are inclusive and taken in the project time zone."""
from django.db.models import Count, DecimalField, F, Max, OuterRef, Subquery, Sum, Value
from django.db.models.functions import Coalesce, TruncMonth
from django.utils import timezone

from apps.accounts.models import User
from apps.crm.models import Order, OrderMaterial, OrderWork, Payout

ZERO = Value(0, output_field=DecimalField(max_digits=14, decimal_places=2))
DEC = DecimalField(max_digits=14, decimal_places=2)


def _day(value):
    return timezone.localtime(value).date().isoformat() if value else ""


def orders_report(date_from, date_to, user_id=None):
    works = (OrderWork.objects.filter(order=OuterRef("pk")).values("order")
             .annotate(s=Sum("price")).values("s"))
    materials = (OrderMaterial.objects.filter(order=OuterRef("pk")).values("order")
                 .annotate(s=Sum(F("price") * F("count"), output_field=DEC)).values("s"))
    qs = Order.objects.filter(created_at__date__gte=date_from, created_at__date__lte=date_to)
    if user_id:
        qs = qs.filter(user_id=user_id)
    qs = qs.annotate(
        month=TruncMonth("created_at"),
        revenue_value=Coalesce(Subquery(works, output_field=DEC), ZERO)
        + Coalesce(Subquery(materials, output_field=DEC), ZERO))
    rows = (qs.values("user__email", "month", "status")
            .annotate(orders=Count("id"), revenue=Sum("revenue_value"))
            .order_by("user__email", "month", "status"))
    return (["Користувач", "Місяць", "Статус", "Замовлень", "Виручка (роботи + матеріали)"],
            [[r["user__email"], r["month"].strftime("%Y-%m"), r["status"], r["orders"], r["revenue"]]
             for r in rows])


def payouts_report(date_from, date_to, user_id=None):
    qs = Payout.objects.filter(created_at__date__gte=date_from, created_at__date__lte=date_to)
    if user_id:
        qs = qs.filter(user_id=user_id)
    rows = (qs.values("user__email", "employee__name")
            .annotate(payouts=Count("id"), amount=Sum("total_amount"), commission=Sum("total_commission"))
            .order_by("user__email", "employee__name"))
    return (["Користувач", "Працівник", "Виплат", "Сума робіт", "Виплачено"],
            [[r["user__email"], r["employee__name"] or "—", r["payouts"], r["amount"], r["commission"]]
             for r in rows])


def activity_report(date_from, date_to, user_id=None):
    qs = User.objects.annotate(last_order=Max("orders__created_at"))
    if user_id:
        qs = qs.filter(pk=user_id)
    rows = []
    for u in qs.order_by("email"):
        joined = timezone.localtime(u.date_joined).date()
        rows.append([u.email, u.company_name, _day(u.date_joined),
                     "так" if date_from <= joined <= date_to else "ні",
                     _day(u.last_login), _day(u.last_order)])
    return (["Користувач", "Компанія", "Реєстрація", "Зареєстрований у періоді", "Останній вхід",
             "Останнє замовлення"], rows)


REPORTS = {
    "orders": ("Замовлення", orders_report),
    "payouts": ("Виплати", payouts_report),
    "activity": ("Активність", activity_report),
}
