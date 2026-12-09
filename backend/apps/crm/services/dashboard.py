"""Dashboard statistics for one user. Revenue = works + materials of finished orders
(completed and archived), dated by `closed_at` (falling back to `created_at`)."""
from collections import defaultdict
from decimal import Decimal

from django.db.models.functions import Coalesce
from django.utils import timezone

from apps.common.utils import num
from apps.crm.filters import day_start
from apps.crm.models import Client, Employee, Order, OrderWork
from apps.crm.services.payments import MONEY, order_paid_expr, order_total_expr

MONTHS = 6
DONE = (Order.COMPLETED, Order.ARCHIVED)


def month_key(d):
    return d.year * 12 + d.month - 1


def shift_month(first_day, delta):
    idx = month_key(first_day) + delta
    return first_day.replace(year=idx // 12, month=idx % 12 + 1, day=1)


def build_dashboard(user):
    today = timezone.localdate()
    this_month = today.replace(day=1)
    first_month = shift_month(this_month, -(MONTHS - 1))
    since = day_start(first_month)

    orders = Order.objects.filter(user=user)
    done = (orders.filter(status__in=DONE)
            .annotate(done_at=Coalesce("closed_at", "created_at"), total=order_total_expr())
            .filter(done_at__gte=since).values_list("done_at", "total"))

    revenue = defaultdict(Decimal)
    count = defaultdict(int)
    for done_at, total in done:
        k = month_key(timezone.localtime(done_at).date())
        revenue[k] += total or Decimal("0")
        count[k] += 1

    monthly = []
    for i in range(MONTHS):
        m = shift_month(first_month, i)
        k = month_key(m)
        monthly.append({"month": m.strftime("%Y-%m"), "revenue": num(revenue[k]), "completed": count[k]})

    cur, prev = month_key(this_month), month_key(shift_month(this_month, -1))
    cur_count = count[cur]

    status_counts = {s: 0 for s in (Order.NEW, Order.COMPLETED, Order.ARCHIVED)}
    for s in orders.values_list("status", flat=True):
        status_counts[s] = status_counts.get(s, 0) + 1

    month_start = day_start(this_month)
    top = defaultdict(lambda: {"amount": Decimal("0"), "works": 0})
    works = (OrderWork.objects.filter(order__user=user, order__status__in=DONE, employee__isnull=False)
             .annotate(done_at=Coalesce("order__closed_at", "order__created_at"))
             .filter(done_at__gte=month_start).values_list("employee_id", "price"))
    for emp_id, price in works:
        top[emp_id]["amount"] += price
        top[emp_id]["works"] += 1
    names = dict(Employee.objects.filter(user=user, pk__in=top.keys()).values_list("pk", "name"))
    top_employees = sorted(
        ({"id": str(pk), "name": names.get(pk, ""), "amount": num(v["amount"]), "works": v["works"]}
         for pk, v in top.items()),
        key=lambda x: (-x["amount"], x["name"]))[:5]

    debts = (orders.filter(status__in=DONE, client__isnull=False)
             .annotate(total=order_total_expr(), paid=order_paid_expr())
             .values_list("client_id", "total", "paid"))
    by_client = defaultdict(lambda: {"debt": Decimal("0"), "orders": 0})
    for client_id, total, paid in debts:
        owed = total - paid
        if owed > 0:
            by_client[client_id]["debt"] += owed
            by_client[client_id]["orders"] += 1
    client_rows = {c.pk: c for c in Client.objects.filter(user=user, pk__in=by_client.keys())}
    debtors = sorted(
        ({"id": str(pk), "name": client_rows[pk].name, "phone": client_rows[pk].phone,
          "debt": num(v["debt"]), "orders": v["orders"]} for pk, v in by_client.items() if pk in client_rows),
        key=lambda x: (-x["debt"], x["name"]))
    total_debt = sum((v["debt"] for v in by_client.values()), Decimal("0"))

    clients = Client.objects.filter(user=user)
    return {
        "kpis": {
            "revenue": num(revenue[cur]),
            "revenuePrev": num(revenue[prev]),
            "completed": cur_count,
            "completedPrev": count[prev],
            "avgCheck": num(revenue[cur] / cur_count) if cur_count else 0.0,
            "inWork": status_counts[Order.NEW],
            "clients": clients.count(),
            "newClients": clients.filter(created_at__gte=month_start).count(),
            "debt": num(total_debt),
            "debtOrders": sum(v["orders"] for v in by_client.values()),
        },
        "debtors": debtors[:5],
        "monthly": monthly,
        "statuses": status_counts,
        "topEmployees": top_employees,
    }
