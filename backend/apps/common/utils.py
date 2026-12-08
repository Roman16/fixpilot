import datetime as dt
from decimal import ROUND_HALF_UP, Decimal


def iso(value):
    """Aware datetime -> ISO-8601 UTC string like JS `toISOString`; None stays None."""
    if value is None:
        return None
    return value.astimezone(dt.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def num(value):
    """Decimal/int/float -> JSON number (None stays None)."""
    if value is None:
        return None
    return float(value)


def money(value):
    """Any number -> Decimal rounded to 2 places."""
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
