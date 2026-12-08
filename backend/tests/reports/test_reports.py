"""Plan step 13 / AC 14: admin reports.

The spec leaves URLs/params open, so these tests pin the following contract (to be mirrored by the
implementation or renegotiated with the planner):
  * the admin index page contains a link whose text is "Звіти" -> reports page (staff only);
  * that page accepts GET params: report=orders|payouts|activity, date_from=YYYY-MM-DD,
    date_to=YYYY-MM-DD (inclusive), user=<user pk> (optional), export=csv;
  * with export=csv the response is text/csv with a Content-Disposition attachment; rows are checked
    loosely (a row must contain all expected cell values; numbers compared numerically).
"""
import csv
import datetime as dt
import io
import re

import pytest
from django.test import Client

from tests.factories import ClientFactory, EmployeeFactory, PayoutFactory, UserFactory, make_order

pytestmark = pytest.mark.django_db


def utc(y, m, d):
    return dt.datetime(y, m, d, 12, tzinfo=dt.timezone.utc)


@pytest.fixture
def staff_web():
    s = UserFactory(email="staff@example.com", is_staff=True, is_superuser=True)
    c = Client()
    c.force_login(s)
    return c


@pytest.fixture
def reports_url(staff_web):
    html = staff_web.get("/admin/").content.decode()
    m = re.search(r'<a[^>]+href="([^"]+)"[^>]*>\s*Звіти\s*</a>', html)
    assert m, 'admin index must link to "Звіти"'
    return m.group(1)


def rows_of(response):
    assert response.status_code == 200
    assert response["Content-Type"].startswith("text/csv")
    assert "attachment" in response["Content-Disposition"]
    return list(csv.reader(io.StringIO(response.content.decode("utf-8-sig"))))


def has_row(rows, *needles):
    def eq(cell, needle):
        if isinstance(needle, (int, float)):
            try:
                return abs(float(cell.replace(",", ".").replace(" ", "")) - needle) < 0.005
            except ValueError:
                return False
        return needle in cell
    return any(all(any(eq(c, n) for c in row) for n in needles) for row in rows)


@pytest.fixture
def data():
    a = UserFactory(email="alpha@example.com", last_login=utc(2024, 3, 20))
    b = UserFactory(email="beta@example.com")
    # alpha: March completed 2 orders (works 1000 + 500, materials 2*100), April new order
    make_order(a, status="completed", works=[("w", 1000, None)], materials=[("m", 100, 2)], created_at=utc(2024, 3, 5))
    make_order(a, status="completed", works=[("w", 500, None)], created_at=utc(2024, 3, 25))
    make_order(a, status="new", works=[("w", 70, None)], created_at=utc(2024, 4, 2))
    # outside the range
    make_order(a, status="completed", works=[("w", 9999, None)], created_at=utc(2023, 1, 5))
    make_order(b, status="archived", works=[("w", 300, None)], created_at=utc(2024, 3, 10))
    emp = EmployeeFactory(user=a, name="Майстер-Звіт")
    PayoutFactory(user=a, employee=emp, total_amount=1500, total_commission=150, commission=10,
                  created_at=utc(2024, 3, 28))
    return a, b


RANGE = {"date_from": "2024-03-01", "date_to": "2024-04-30", "export": "csv"}


def test_orders_report_counts_and_revenue(staff_web, reports_url, data):
    a, b = data
    rows = rows_of(staff_web.get(reports_url, {**RANGE, "report": "orders"}))
    assert has_row(rows, "alpha@example.com", "2024-03", "completed", 2, 1700)  # 1000+200+500
    assert has_row(rows, "alpha@example.com", "2024-04", "new", 1, 70)
    assert has_row(rows, "beta@example.com", "2024-03", "archived", 1, 300)
    assert not has_row(rows, 9999)  # out of range excluded


def test_orders_report_user_filter(staff_web, reports_url, data):
    a, b = data
    rows = rows_of(staff_web.get(reports_url, {**RANGE, "report": "orders", "user": b.pk}))
    assert has_row(rows, "beta@example.com") and not has_row(rows, "alpha@example.com")


def test_payouts_report_per_user_and_employee(staff_web, reports_url, data):
    rows = rows_of(staff_web.get(reports_url, {**RANGE, "report": "payouts"}))
    assert has_row(rows, "alpha@example.com", "Майстер-Звіт", 1500, 150)
    narrow = rows_of(staff_web.get(reports_url, {**RANGE, "report": "payouts", "date_from": "2024-04-01"}))
    assert not has_row(narrow, "Майстер-Звіт")


def test_activity_report(staff_web, reports_url, data):
    rows = rows_of(staff_web.get(reports_url, {**RANGE, "report": "activity"}))
    assert has_row(rows, "alpha@example.com", "2024-03-20", "2024-04-02")  # last_login, last order date
    assert has_row(rows, "beta@example.com", "2024-03-10")


def test_html_view_renders_for_staff(staff_web, reports_url, data):
    r = staff_web.get(reports_url, {"date_from": "2024-03-01", "date_to": "2024-04-30", "report": "orders"})
    assert r.status_code == 200 and "alpha@example.com" in r.content.decode()


@pytest.mark.parametrize("params", [{}, {"export": "csv", "report": "orders"}])
def test_staff_only(user, reports_url, params):
    anon = Client()
    r = anon.get(reports_url, params)
    assert r.status_code in (302, 403) and (r.status_code == 403 or "/login" in r["Location"])
    web = Client(); web.force_login(user)
    r = web.get(reports_url, params)
    assert r.status_code in (302, 403) and (r.status_code == 403 or "/login" in r["Location"])
