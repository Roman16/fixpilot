"""Plan step 3 / AC 2: model constraints."""
import datetime as dt

import pytest
from django.db import IntegrityError, transaction

from tests.factories import (ClientFactory, EmployeeFactory, OrderFactory, PayoutFactory, UserFactory,
                             VehicleFactory, add_material, add_work)

pytestmark = pytest.mark.django_db


def models():
    from apps.accounts.models import User
    from apps.crm import models as m
    return User, m


def test_user_uses_email_as_username_and_has_no_username():
    User, _ = models()
    assert User.USERNAME_FIELD == "email"
    assert "username" not in {f.name for f in User._meta.get_fields()}
    for f in ("company_name", "phone", "address", "logo", "is_active", "is_staff", "last_login", "date_joined"):
        assert f in {x.name for x in User._meta.get_fields()}


def test_user_email_unique_case_insensitive():
    User, _ = models()
    User.objects.create_user(email="A@Example.com", password="x")
    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.create_user(email="a@example.com", password="x")


@pytest.mark.parametrize("factory", [ClientFactory, EmployeeFactory])
def test_phone_unique_per_user_when_not_empty(factory):
    u1, u2 = UserFactory(), UserFactory()
    factory(user=u1, phone="+380501112233")
    factory(user=u2, phone="+380501112233")  # other tenant: fine
    with pytest.raises(IntegrityError), transaction.atomic():
        factory(user=u1, phone="+380501112233")


@pytest.mark.parametrize("factory", [ClientFactory, EmployeeFactory])
def test_empty_phone_not_unique(factory):
    u = UserFactory()
    factory(user=u, phone="")
    factory(user=u, phone="")


def test_vehicle_share_token_generated_on_create_and_unique():
    _, m = models()
    v = VehicleFactory()
    assert isinstance(v.share_token, str) and len(v.share_token) == 32
    int(v.share_token, 16)
    other = VehicleFactory()
    assert other.share_token != v.share_token
    with pytest.raises(IntegrityError), transaction.atomic():
        m.Vehicle.objects.filter(pk=other.pk).update(share_token=v.share_token)


def test_vehicle_share_token_nullable_many_nulls():
    _, m = models()
    a, b = VehicleFactory(), VehicleFactory()
    m.Vehicle.objects.filter(pk__in=[a.pk, b.pk]).update(share_token=None)
    assert m.Vehicle.objects.filter(share_token__isnull=True).count() == 2


def test_service_template_one_per_user():
    _, m = models()
    u = UserFactory()
    m.ServiceTemplate.objects.create(user=u, works=[], materials=[], packages=[])
    with pytest.raises(IntegrityError), transaction.atomic():
        m.ServiceTemplate.objects.create(user=u, works=[], materials=[], packages=[])


@pytest.mark.parametrize("path", ["accounts.User", "crm.Client", "crm.Vehicle", "crm.Employee", "crm.Order",
                                  "crm.Payout", "crm.ServiceTemplate"])
def test_mongo_id_nullable_unique_char24(path):
    from django.apps import apps
    model = apps.get_model(path)
    f = model._meta.get_field("mongo_id")
    assert f.null and f.unique and f.max_length == 24


def test_mongo_id_unique_enforced_but_nulls_repeat():
    ClientFactory(); ClientFactory()  # both null
    ClientFactory(mongo_id="a" * 24)
    with pytest.raises(IntegrityError), transaction.atomic():
        ClientFactory(mongo_id="a" * 24)


def test_timestamps_can_be_preserved():
    ts = dt.datetime(2020, 1, 2, 3, 4, 5, tzinfo=dt.timezone.utc)
    c = ClientFactory(created_at=ts, updated_at=ts)
    c.refresh_from_db()
    assert c.created_at == ts and c.updated_at == ts


def test_order_status_choices_and_index():
    _, m = models()
    assert {v for v, _ in m.Order._meta.get_field("status").choices} == {"new", "completed", "archived"}
    index_fields = [tuple(i.fields) for i in m.Order._meta.indexes]
    assert ("user", "created_at") in index_fields or ("user_id", "created_at") in index_fields


def test_money_fields_are_decimal_12_2():
    _, m = models()
    for model, name in [(m.OrderWork, "price"), (m.OrderMaterial, "price"), (m.Payout, "total_amount"),
                        (m.Payout, "total_commission")]:
        f = model._meta.get_field(name)
        assert (f.max_digits, f.decimal_places) == (12, 2), (model, name)
    rate = m.Employee._meta.get_field("commission_rate")
    assert (rate.max_digits, rate.decimal_places, rate.null) == (5, 2, True)


def test_material_count_defaults_to_one():
    o = OrderFactory()
    from apps.crm.models import OrderMaterial
    mat = OrderMaterial.objects.create(order=o, position=0, name="x", price=1)
    assert mat.count == 1


def test_delete_client_cascades_to_vehicles_and_orders():
    _, m = models()
    o = OrderFactory()
    add_work(o); add_material(o)
    o.client.delete()
    assert not m.Vehicle.objects.exists() and not m.Order.objects.exists()
    assert not m.OrderWork.objects.exists() and not m.OrderMaterial.objects.exists()


def test_delete_vehicle_cascades_to_orders():
    _, m = models()
    o = OrderFactory()
    o.vehicle.delete()
    assert not m.Order.objects.exists()
    assert m.Client.objects.count() == 1


def test_order_client_and_vehicle_nullable():
    o = OrderFactory(client=None, vehicle=None)
    o.refresh_from_db()
    assert o.client_id is None and o.vehicle_id is None


def test_delete_employee_sets_null_and_keeps_payout():
    _, m = models()
    p = PayoutFactory()
    emp = p.employee
    o = OrderFactory(user=p.user)
    w = add_work(o, employee=emp, payout=p)
    emp.delete()
    w.refresh_from_db(); p.refresh_from_db()
    assert w.employee_id is None and w.payout_id == p.pk
    assert p.employee_id is None


def test_delete_payout_sets_work_payout_null():
    p = PayoutFactory()
    w = add_work(OrderFactory(user=p.user), payout=p)
    p.delete()
    w.refresh_from_db()
    assert w.payout_id is None


def test_payout_orders_m2m():
    p = PayoutFactory()
    o = OrderFactory(user=p.user)
    p.orders.add(o)
    assert list(p.orders.all()) == [o]


def test_delete_user_cascades():
    _, m = models()
    o = OrderFactory()
    o.user.delete()
    assert not m.Client.objects.exists() and not m.Order.objects.exists()
