from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction

from apps.crm.models import Order, OrderWork, Payout


def unpaid_works(user):
    return (OrderWork.objects
            .filter(order__user=user, order__status=Order.COMPLETED, payout__isnull=True, employee__isnull=False)
            .select_related("order__vehicle", "employee").order_by("order_id", "position", "id"))


def rate_of(employee):
    return employee.commission_rate or Decimal(0)


def create_payouts(user):
    """One payout per employee with unpaid works on completed orders; archives the orders. Atomic."""
    with transaction.atomic():
        by_employee = defaultdict(list)
        for w in unpaid_works(user):
            by_employee[w.employee].append(w)
        if not by_employee:
            return []
        payouts = []
        for employee, works in by_employee.items():
            total = sum((w.price for w in works), Decimal(0))
            rate = rate_of(employee)
            payout = Payout.objects.create(
                user=user, employee=employee, total_amount=total, commission=rate,
                total_commission=(total * rate / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
            payout.orders.set({w.order_id for w in works})
            OrderWork.objects.filter(pk__in=[w.pk for w in works]).update(payout=payout)
            payouts.append(payout)
        Order.objects.filter(user=user, status=Order.COMPLETED).update(status=Order.ARCHIVED)
        return payouts
