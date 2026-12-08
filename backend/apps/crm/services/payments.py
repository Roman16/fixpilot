"""Order totals, payments and debts. An order is paid when payments cover its total (works + materials)."""
from decimal import Decimal

from django.db import transaction
from django.db.models import DecimalField, ExpressionWrapper, F, OuterRef, Subquery, Sum, Value
from django.db.models.functions import Coalesce
from rest_framework.exceptions import ValidationError

from apps.common.utils import money
from apps.crm.models import Order, OrderMaterial, OrderWork, Payment

MONEY = DecimalField(max_digits=14, decimal_places=2)
ZERO = Value(Decimal("0"), output_field=MONEY)
UNPAID, PARTIAL, PAID = "unpaid", "partial", "paid"
PAYMENT_STATUSES = {UNPAID, PARTIAL, PAID}


def order_total_expr():
    works = (OrderWork.objects.filter(order=OuterRef("pk")).values("order")
             .annotate(s=Sum("price")).values("s"))
    materials = (OrderMaterial.objects.filter(order=OuterRef("pk")).values("order")
                 .annotate(s=Sum(ExpressionWrapper(F("price") * F("count"), output_field=MONEY))).values("s"))
    return (Coalesce(Subquery(works, output_field=MONEY), ZERO)
            + Coalesce(Subquery(materials, output_field=MONEY), ZERO))


def order_paid_expr():
    paid = Payment.objects.filter(order=OuterRef("pk")).values("order").annotate(s=Sum("amount")).values("s")
    return Coalesce(Subquery(paid, output_field=MONEY), ZERO)


def payment_status(total, paid):
    if paid >= total:
        return PAID
    return PARTIAL if paid > 0 else UNPAID


def order_total(order):
    works = sum((w.price for w in order.works.all()), Decimal("0"))
    materials = sum((m.price * m.count for m in order.materials.all()), Decimal("0"))
    return money(works + materials)


def order_paid(order):
    return money(sum((p.amount for p in order.payments.all()), Decimal("0")))


def add_payment(order, amount, method):
    amount = money(amount)
    with transaction.atomic():
        Order.objects.select_for_update().get(pk=order.pk)  # two simultaneous payments must not overpay
        order = Order.objects.prefetch_related("works", "materials", "payments").get(pk=order.pk)
        debt = order_total(order) - order_paid(order)
        if amount <= 0:
            raise ValidationError("Сума оплати має бути більшою за нуль")
        if amount > debt:
            raise ValidationError("Сума оплати перевищує борг за замовленням")
        Payment.objects.create(order=order, amount=amount, method=method)
    return order


def client_debts(user):
    """{client_id: owed amount} over finished (completed/archived) orders that are not fully paid."""
    rows = (Order.objects.filter(user=user, status__in=(Order.COMPLETED, Order.ARCHIVED), client__isnull=False)
            .annotate(total=order_total_expr(), paid=order_paid_expr())
            .values_list("client_id", "total", "paid"))
    debts = {}
    for client_id, total, paid in rows:
        owed = total - paid
        if owed > 0:
            debts[client_id] = debts.get(client_id, Decimal("0")) + owed
    return debts
