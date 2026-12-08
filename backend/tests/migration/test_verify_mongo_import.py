"""Plan step 15 / AC 16. See mongo_fixtures.py for the pinned command/source contract."""
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from tests.migration.mongo_fixtures import build_source

pytestmark = pytest.mark.django_db


@pytest.fixture
def imported(monkeypatch):
    src, ids = build_source()
    import apps.crm.migration.loader as loader
    monkeypatch.setattr(loader, "get_source", lambda options=None, *a, **k: src)
    call_command("import_mongo", "--skip-files", stdout=StringIO())
    return src, ids


def verify(*args):
    out = StringIO()
    call_command("verify_mongo_import", *args, stdout=out)
    return out.getvalue()


def test_passes_on_consistent_import(imported):
    out = verify("--samples", "50")
    assert out.strip()


def test_count_mismatch_fails(imported):
    from apps.crm.models import Client
    Client.objects.filter(mongo_id=str(imported[1]["c2"])).delete()
    with pytest.raises((CommandError, SystemExit)):
        verify()


def test_per_user_count_mismatch_fails(imported):
    # same total, wrong owner
    from apps.crm.models import Client
    from apps.accounts.models import User
    u2 = User.objects.get(mongo_id=str(imported[1]["u2"]))
    Client.objects.filter(mongo_id=str(imported[1]["c2"])).update(user=u2)
    with pytest.raises((CommandError, SystemExit)):
        verify()


def test_money_sum_mismatch_fails(imported):
    from apps.crm.models import OrderWork
    OrderWork.objects.filter(name="Масло").update(price=1)
    with pytest.raises((CommandError, SystemExit)):
        verify()


def test_money_within_tolerance_passes(imported):
    from apps.crm.models import OrderWork
    OrderWork.objects.filter(name="Масло").update(price=300.46)  # float source 300.456, diff < 0.01
    verify()


def test_share_token_mismatch_fails(imported):
    from apps.crm.models import Vehicle
    Vehicle.objects.filter(mongo_id=str(imported[1]["v1"])).update(share_token="f" * 32)
    with pytest.raises((CommandError, SystemExit)):
        verify()


def test_order_number_mismatch_fails(imported):
    from apps.crm.models import Order
    Order.objects.filter(mongo_id=str(imported[1]["o1"])).update(order_number=999)
    with pytest.raises((CommandError, SystemExit)):
        verify()


def test_sample_deep_compare_catches_field_difference(imported):
    from apps.crm.models import Client
    Client.objects.filter(mongo_id=str(imported[1]["c1"])).update(name="Підмінено")
    with pytest.raises((CommandError, SystemExit)):
        verify("--samples", "1000")  # sample >= collection size -> every document compared
