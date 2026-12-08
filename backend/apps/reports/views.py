import csv
import datetime as dt

from django.contrib import admin
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from apps.accounts.models import User

from .queries import REPORTS


def _date(value, default):
    try:
        return dt.date.fromisoformat(value)
    except (TypeError, ValueError):
        return default


def reports_view(request):
    """Staff-only (wrapped in admin_view): ?report=orders|payouts|activity&date_from&date_to&user&export=csv"""
    today = timezone.localdate()
    kind = request.GET.get("report") if request.GET.get("report") in REPORTS else "orders"
    date_from = _date(request.GET.get("date_from"), today - dt.timedelta(days=30))
    date_to = _date(request.GET.get("date_to"), today)
    user_id = request.GET.get("user") or None
    if user_id and not str(user_id).isdigit():
        user_id = None
    title, query = REPORTS[kind]
    headers, rows = query(date_from, date_to, user_id)

    if request.GET.get("export") == "csv":
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="report-{kind}-{date_from}-{date_to}.csv"'
        response.write("﻿")
        writer = csv.writer(response)
        writer.writerow(headers)
        writer.writerows(rows)
        return response

    context = {
        **admin.site.each_context(request),
        "title": f"Звіти: {title}", "kind": kind, "reports": [(k, v[0]) for k, v in REPORTS.items()],
        "date_from": date_from.isoformat(), "date_to": date_to.isoformat(), "user_id": user_id or "",
        "users": User.objects.order_by("email"), "headers": headers, "rows": rows,
    }
    return render(request, "admin/reports/report.html", context)
