"""Source of Mongo documents. `get_source(options)` returns {collection: iterable of dicts};
tests replace it with an in-memory dict."""
from django.conf import settings
from django.core.management.base import CommandError

COLLECTIONS = ["users", "clients", "vehicles", "employees", "orders", "payouts", "servicetemplates"]


def get_source(options=None):
    import pymongo

    if not settings.MONGODB_URI:
        raise CommandError("MONGODB_URI is not set")
    client = pymongo.MongoClient(settings.MONGODB_URI, tz_aware=True)  # read-only use
    db = client.get_default_database()
    return {name: list(db[name].find()) for name in COLLECTIONS}
