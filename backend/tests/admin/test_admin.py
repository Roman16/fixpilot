"""Plan step 12 / AC 14: admin."""
import pytest
from django.apps import apps
from django.contrib import admin
from django.test import Client, RequestFactory
from django.urls import reverse

from tests.conftest import client_for
from tests.factories import (ClientFactory, EmployeeFactory, OrderFactory, PayoutFactory, UserFactory,
                             VehicleFactory, add_material, add_work)

pytestmark = pytest.mark.django_db

MODELS = ["accounts.User", "crm.Client", "crm.Vehicle", "crm.Employee", "crm.Order", "crm.Payout",
          "crm.ServiceTemplate"]


@pytest.fixture
def staff(db):
    return UserFactory(email="staff@example.com", is_staff=True, is_superuser=True)


@pytest.fixture
def staff_web(staff):
    c = Client()
    c.force_login(staff)
    return c


def changelist(path):
    app, name = path.lower().split(".")
    return reverse(f"admin:{app}_{name}_changelist")


@pytest.mark.parametrize("path", MODELS)
def test_staff_opens_changelist(staff_web, path):
    assert staff_web.get(changelist(path)).status_code == 200


@pytest.mark.parametrize("path", MODELS)
def test_all_models_registered(path):
    assert apps.get_model(path) in admin.site._registry


@pytest.mark.parametrize("path", MODELS)
def test_non_staff_and_anonymous_cannot_access(user, path):
    web = Client()
    r = web.get(changelist(path))
    assert r.status_code == 302 and "/login" in r["Location"]
    web.force_login(user)  # regular, non-staff
    r = web.get(changelist(path))
    assert r.status_code == 302 and "/login" in r["Location"]
    assert web.get("/admin/").status_code == 302


@pytest.mark.parametrize("path", ["crm.Client", "crm.Vehicle", "crm.Employee", "crm.Order", "crm.Payout",
                                  "crm.ServiceTemplate"])
def test_search_and_user_filter_configured(path):
    ma = admin.site._registry[apps.get_model(path)]
    assert ma.search_fields, path
    assert any(f == "user" or (isinstance(f, str) and f.startswith("user")) or getattr(f, "__name__", "") ==
               "user" for f in ma.list_filter), path


def test_staff_sees_all_users_data(staff_web, user, other_user):
    ClientFactory(user=user, name="КлієнтА-унікальний")
    ClientFactory(user=other_user, name="КлієнтБ-унікальний")
    html = staff_web.get(changelist("crm.Client")).content.decode()
    assert "КлієнтА-унікальний" in html and "КлієнтБ-унікальний" in html


def test_order_change_page_has_work_and_material_inlines(staff_web, user):
    o = OrderFactory(user=user)
    add_work(o, "УнікальнаРобота"); add_material(o, "УнікальнийМатеріал")
    html = staff_web.get(reverse("admin:crm_order_change", args=[o.pk])).content.decode()
    assert "УнікальнаРобота" in html and "УнікальнийМатеріал" in html


def test_client_change_page_has_vehicle_inline(staff_web, user):
    c = ClientFactory(user=user)
    VehicleFactory(client=c, brand="УнікальнийБренд")
    html = staff_web.get(reverse("admin:crm_client_change", args=[c.pk])).content.decode()
    assert "УнікальнийБренд" in html


def test_user_changelist_columns_and_order_count(staff_web, user):
    OrderFactory(user=user); OrderFactory(user=user); OrderFactory(user=user)
    from apps.accounts.models import User
    ma = admin.site._registry[User]
    cols = [c for c in ma.list_display]
    assert "email" in cols and "is_active" in cols and "last_login" in cols and "date_joined" in cols
    assert any("company" in str(c) for c in cols) and len(cols) >= 6  # + order count
    html = staff_web.get(changelist("accounts.User")).content.decode()
    assert user.email in html


def _action(name_ukr):
    from apps.accounts.models import User
    ma = admin.site._registry[User]
    req = RequestFactory().get("/admin/")
    req.user = UserFactory(is_staff=True, is_superuser=True)
    for key, (_func, action_name, desc) in ma.get_actions(req).items():
        if str(desc) == name_ukr:
            return action_name
    pytest.fail(f"admin action {name_ukr!r} not found")


def test_block_and_unblock_actions(staff_web, user, password):
    block, unblock = _action("Заблокувати"), _action("Розблокувати")
    url = changelist("accounts.User")
    staff_web.post(url, {"action": block, "_selected_action": [user.pk]})
    user.refresh_from_db()
    assert user.is_active is False
    # blocked user: API cookie is rejected and login is 403
    assert client_for(user).get("/api/profile").status_code == 401
    r = client_for(user).post("/api/auth/login", {"email": user.email, "password": password}, format="json")
    assert r.status_code == 403
    staff_web.post(url, {"action": unblock, "_selected_action": [user.pk]})
    user.refresh_from_db()
    assert user.is_active is True
    assert client_for(user).get("/api/profile").status_code == 200


def test_staff_can_set_password_with_builtin_form(staff_web, user):
    url = reverse("admin:accounts_user_password_change", args=[user.pk])
    assert staff_web.get(url).status_code == 200
    r = staff_web.post(url, {"password1": "Brand-new-pass-77", "password2": "Brand-new-pass-77"})
    assert r.status_code == 302
    user.refresh_from_db()
    assert user.check_password("Brand-new-pass-77")
    login = client_for(user).post("/api/auth/login", {"email": user.email, "password": "Brand-new-pass-77"},
                                  format="json")
    assert login.status_code == 200


def test_staff_can_open_other_users_object_for_editing(staff_web, other_user):
    c = ClientFactory(user=other_user)
    assert staff_web.get(reverse("admin:crm_client_change", args=[c.pk])).status_code == 200
    e = EmployeeFactory(user=other_user)
    assert staff_web.get(reverse("admin:crm_employee_change", args=[e.pk])).status_code == 200
    p = PayoutFactory(user=other_user)
    assert staff_web.get(reverse("admin:crm_payout_change", args=[p.pk])).status_code == 200
