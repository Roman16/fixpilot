import re
from datetime import date, datetime, time, timedelta

from django.utils import timezone
from rest_framework.exceptions import ValidationError

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ORDER_STATUSES = {"new", "completed", "archived"}


def parse_date(params, name):
    raw = params.get(name, "").strip()
    if not raw:
        return None
    if not DATE_RE.match(raw):
        raise ValidationError("Некоректна дата")
    try:
        return date.fromisoformat(raw)
    except ValueError:
        raise ValidationError("Некоректна дата")


def day_start(d):
    return timezone.make_aware(datetime.combine(d, time.min), timezone.get_current_timezone())


def parse_date_range(params, from_key, to_key):
    """Return (start, end) aware datetimes: start inclusive, end exclusive; either may be None."""
    d_from = parse_date(params, from_key)
    d_to = parse_date(params, to_key)
    if d_from and d_to and d_from > d_to:
        raise ValidationError("Дата початку не може бути пізніше дати завершення")
    return (day_start(d_from) if d_from else None,
            day_start(d_to + timedelta(days=1)) if d_to else None)


def parse_statuses(params):
    raw = params.get("status", "").strip()
    if not raw:
        return None
    values = [s.strip() for s in raw.split(",")]
    if any(s not in ORDER_STATUSES for s in values):
        raise ValidationError("Некоректний статус замовлення")
    return values


def apply_range(qs, field, bounds):
    start, end = bounds
    if start:
        qs = qs.filter(**{f"{field}__gte": start})
    if end:
        qs = qs.filter(**{f"{field}__lt": end})
    return qs
