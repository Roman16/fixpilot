"""Plan step 14 / AC 15. See mongo_fixtures.py for the pinned command/source contract."""
import datetime as dt
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from tests.factories import UserFactory
from tests.migration.mongo_fixtures import T0, T1, build_source, clone

pytestmark = pytest.mark.django_db


@pytest.fixture
def source(monkeypatch):
    src, ids = build_source()
    import apps.crm.migration.loader as loader
    monkeypatch.setattr(loader, "get_source", lambda options=None, *a, **k: src)
    return src, ids


def run(*args):
    out = StringIO()
    call_command("import_mongo", "--skip-files", *args, stdout=out)
    return out.getvalue()


def test_imports_all_collections_with_mongo_id_mapping(source):
    from apps.accounts.models import User
    from apps.crm import models as m
    src, ids = source
    run()
    assert User.objects.count() == 2 and m.Client.objects.count() == 3 and m.Employee.objects.count() == 1
    assert m.Payout.objects.count() == 1 and m.ServiceTemplate.objects.count() == 1
    c1 = m.Client.objects.get(mongo_id=str(ids["c1"]))
    assert c1.user.mongo_id == str(ids["u1"]) and c1.name == "Клієнт 1"
    v1 = m.Vehicle.objects.get(mongo_id=str(ids["v1"]))
    assert v1.client == c1 and v1.user == c1.user


def test_user_email_lowercased_and_hash_prefixed(source):
    from apps.accounts.models import User
    run()
    u = User.objects.get(mongo_id=str(source[1]["u1"]))
    assert u.email == "boss@example.com"
    assert u.password == "bcrypt$" + source[0]["users"][0]["password"]
    assert u.company_name == "СТО Один" and u.phone == "+380500000001"
    assert User.objects.get(email="second@example.com").password.startswith("bcrypt$$2a$")


def test_timestamps_order_numbers_and_share_tokens_preserved(source):
    from apps.crm import models as m
    src, ids = source
    run()
    c = m.Client.objects.get(mongo_id=str(ids["c1"]))
    assert c.created_at == T0 and c.updated_at == T1 and c.visit_at == T1
    o = m.Order.objects.get(mongo_id=str(ids["o1"]))
    assert o.order_number == 17 and o.status == "archived" and o.created_at == T0
    assert m.Vehicle.objects.get(mongo_id=str(ids["v1"])).share_token == "a1" * 16
    assert m.Vehicle.objects.get(mongo_id=str(ids["v2"])).share_token is None  # stays null
    assert m.Vehicle.objects.get(mongo_id=str(ids["v2"])).mileage is None


def test_orders_works_materials_transform(source):
    from apps.crm import models as m
    src, ids = source
    run()
    o = m.Order.objects.get(mongo_id=str(ids["o1"]))
    works = list(o.works.order_by("position"))
    assert [w.name for w in works] == ["Масло", "Невідомий"]
    assert float(works[0].price) == 300.46  # float rounded to 2 decimals
    assert works[0].employee.mongo_id == str(ids["e1"]) and works[0].payout.mongo_id == str(ids["p1"])
    assert works[1].employee is None  # unknown employee -> null
    mat = o.materials.get()
    assert (mat.name, float(mat.price), float(mat.count)) == ("Олива", 99.99, 2.0)
    assert not hasattr(mat, "junk")


def test_closed_at_parsing(source):
    from apps.crm import models as m
    src, ids = source
    run()
    ok = m.Order.objects.get(mongo_id=str(ids["o1"])).closed_at
    assert ok == dt.datetime(2023, 6, 10, 10, 0, tzinfo=dt.timezone.utc)
    assert m.Order.objects.get(mongo_id=str(ids["o2"])).closed_at is None  # unparseable -> null
    assert m.Order.objects.get(mongo_id=str(ids["o3"])).closed_at is None


def test_orphans_skipped_or_nulled_and_reported(source):
    from apps.crm import models as m
    src, ids = source
    out = run()
    assert not m.Vehicle.objects.filter(mongo_id=str(ids["orphan_v"])).exists()
    orphan = m.Order.objects.get(mongo_id=str(ids["o_orphan"]))
    assert orphan.client is None and orphan.vehicle is not None
    assert str(ids["orphan_v"]) in out  # skipped vehicle reported
    assert str(ids["o_orphan"]) in out  # order with null FK reported
    assert str(ids["o2"]) in out  # unparseable closedAt reported
    assert "junk" in out  # unknown material key reported


def test_payout_m2m_commission_and_template(source):
    from apps.crm import models as m
    src, ids = source
    run()
    p = m.Payout.objects.get()
    assert [o.mongo_id for o in p.orders.all()] == [str(ids["o1"])]
    assert p.employee.mongo_id == str(ids["e1"]) and float(p.commission) == 10 and float(p.total_amount) == 300.46
    t = m.ServiceTemplate.objects.get()
    assert t.user.mongo_id == str(ids["u1"]) and t.works == [{"name": "A", "price": 1}]


def test_null_commission_rate_stays_null(source):
    from apps.crm import models as m
    src, ids = source
    src["employees"][0].pop("commissionRate")
    run()
    assert m.Employee.objects.get().commission_rate is None


def test_dry_run_rolls_back_everything(source):
    from apps.accounts.models import User
    from apps.crm import models as m
    run("--dry-run")
    assert User.objects.count() == 0 and m.Client.objects.count() == 0 and m.Order.objects.count() == 0


def test_refuses_non_empty_database(source):
    from apps.accounts.models import User
    UserFactory()
    with pytest.raises(CommandError):
        run()
    assert User.objects.count() == 1


def test_duplicate_email_aborts_whole_import(source):
    from apps.accounts.models import User
    from apps.crm import models as m
    src, ids = source
    src["users"][1]["email"] = "BOSS@example.com"
    with pytest.raises(CommandError):
        run()
    assert User.objects.count() == 0 and m.Client.objects.count() == 0


def test_second_run_is_refused_after_successful_import(source):
    run()
    with pytest.raises(CommandError):
        run()
