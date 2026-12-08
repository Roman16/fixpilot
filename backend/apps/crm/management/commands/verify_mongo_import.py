import random
from collections import Counter, defaultdict

from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import User
from apps.crm import models as m
from apps.crm.migration import loader, transform as t

TOLERANCE = 0.01  # per row, Mongo floats vs 2-decimal money

# collection -> (model, scalar-field transform, [(db attr, source field)] foreign keys)
SPECS = {
    "users": (User, t.user_fields, []),
    "clients": (m.Client, t.client_fields, [("user", "userId")]),
    "vehicles": (m.Vehicle, t.vehicle_fields, [("user", "userId"), ("client", "clientId")]),
    "employees": (m.Employee, t.employee_fields, [("user", "userId")]),
    "orders": (m.Order, t.order_fields, [("user", "userId"), ("client", "clientId"), ("vehicle", "vehicleId")]),
    "payouts": (m.Payout, t.payout_fields, [("user", "userId"), ("employee", "employeeId")]),
    "servicetemplates": (m.ServiceTemplate, t.template_fields, [("user", "userId")]),
}


class Command(BaseCommand):
    help = "Compare the imported PostgreSQL data with the MongoDB source. Non-zero exit on any mismatch."

    def add_arguments(self, parser):
        parser.add_argument("--samples", type=int, default=20, help="random documents per collection to deep-compare")

    def handle(self, *args, **options):
        source = {k: list(v) for k, v in loader.get_source(options).items()}
        self.errors = []
        ids = {name: {t.oid(d["_id"]) for d in source.get(name, [])} for name in SPECS}
        expected = self.expected_docs(source, ids)

        self.check_counts(expected)
        self.check_per_user(expected)
        self.check_money(source)
        self.check_tokens_and_numbers(expected)
        self.check_samples(expected, ids, options["samples"])

        if self.errors:
            for e in self.errors:
                self.stderr.write("MISMATCH: " + e)
            raise CommandError(f"Verification failed: {len(self.errors)} mismatch(es)")
        self.stdout.write("OK: " + ", ".join(f"{k}={len(v)}" for k, v in expected.items()))

    # documents the importer should have kept (users/clients missing -> skipped, orphan vehicles -> skipped)
    def expected_docs(self, source, ids):
        docs = {name: list(source.get(name, [])) for name in SPECS}
        owned = lambda name: [d for d in docs[name] if t.oid(d.get("userId")) in ids["users"]]  # noqa: E731
        docs["clients"] = owned("clients")
        client_ids = {t.oid(d["_id"]) for d in docs["clients"]}
        docs["vehicles"] = [d for d in owned("vehicles") if t.oid(d.get("clientId")) in client_ids]
        for name in ("employees", "orders", "payouts", "servicetemplates"):
            docs[name] = owned(name)
        return docs

    def check_counts(self, expected):
        for name, (model, _, _) in SPECS.items():
            if model.objects.count() != len(expected[name]):
                self.errors.append(f"{name}: count {model.objects.count()} in PostgreSQL, "
                                   f"{len(expected[name])} expected from MongoDB")

    def check_per_user(self, expected):
        for name, (model, _, fks) in SPECS.items():
            if not any(a == "user" for a, _ in fks):
                continue
            want = Counter(t.oid(d["userId"]) for d in expected[name])
            got = Counter(model.objects.filter(user__mongo_id__isnull=False)
                          .values_list("user__mongo_id", flat=True))
            if want != got:
                diff = sorted(set(want) ^ set(got) | {u for u in want if want[u] != got.get(u)})
                self.errors.append(f"{name}: per-user counts differ for users {diff}")

    def check_money(self, source):
        users = {t.oid(d["_id"]) for d in source.get("users", [])}
        sums = {"works": defaultdict(float), "materials": defaultdict(float), "payouts": defaultdict(float)}
        rows = {k: defaultdict(int) for k in sums}
        for o in source.get("orders", []):
            u = t.oid(o.get("userId"))
            if u not in users:
                continue
            for w in o.get("works") or []:
                sums["works"][u] += float(w.get("price") or 0)
                rows["works"][u] += 1
            for mat in o.get("materials") or []:
                sums["materials"][u] += float(mat.get("price") or 0) * float(mat.get("count") if mat.get("count") is not None else 1)
                rows["materials"][u] += 1
        for p in source.get("payouts", []):
            u = t.oid(p.get("userId"))
            if u in users:
                sums["payouts"][u] += float(p.get("totalAmount") or 0)
                rows["payouts"][u] += 1

        db = {"works": defaultdict(float), "materials": defaultdict(float), "payouts": defaultdict(float)}
        for u, price in m.OrderWork.objects.values_list("order__user__mongo_id", "price"):
            db["works"][u] += float(price)
        for u, price, count in m.OrderMaterial.objects.values_list("order__user__mongo_id", "price", "count"):
            db["materials"][u] += float(price) * float(count)
        for u, amount in m.Payout.objects.values_list("user__mongo_id", "total_amount"):
            db["payouts"][u] += float(amount)
        for kind in sums:
            for u in set(sums[kind]) | set(db[kind]):
                allowed = TOLERANCE * max(1, rows[kind][u])
                if abs(sums[kind].get(u, 0.0) - db[kind].get(u, 0.0)) > allowed:
                    self.errors.append(f"{kind} sum for user {u}: MongoDB {sums[kind].get(u, 0.0):.2f}, "
                                       f"PostgreSQL {db[kind].get(u, 0.0):.2f}")

    def check_tokens_and_numbers(self, expected):
        tokens = dict(m.Vehicle.objects.values_list("mongo_id", "share_token"))
        for d in expected["vehicles"]:
            if tokens.get(t.oid(d["_id"])) != (d.get("shareToken") or None):
                self.errors.append(f"vehicle {t.oid(d['_id'])}: share token differs")
        numbers = dict(m.Order.objects.values_list("mongo_id", "order_number"))
        for d in expected["orders"]:
            if numbers.get(t.oid(d["_id"])) != (t._int_or_none(d.get("orderNumber")) or 0):
                self.errors.append(f"order {t.oid(d['_id'])}: orderNumber differs")

    def check_samples(self, expected, ids, n):
        for name, (model, transform, fks) in SPECS.items():
            docs = expected[name]
            for doc in random.sample(docs, min(n, len(docs))):
                mongo_id = t.oid(doc["_id"])
                obj = model.objects.filter(mongo_id=mongo_id).first()
                if obj is None:
                    self.errors.append(f"{name} {mongo_id}: missing in PostgreSQL")
                    continue
                for field, want in transform(doc, []).items():
                    got = getattr(obj, field)
                    if field == "logo":
                        continue  # may have been copied to new storage
                    if got != want:
                        self.errors.append(f"{name} {mongo_id}: {field} is {got!r}, expected {want!r}")
                for attr, key in fks:
                    related = getattr(obj, attr)
                    ref = t.oid(doc.get(key))
                    want_ref = ref if ref in ids[{"user": "users", "client": "clients", "vehicle": "vehicles",
                                                  "employee": "employees"}[attr]] else None
                    if (related.mongo_id if related else None) != want_ref and not (
                            attr in ("client", "vehicle") and name == "orders" and want_ref is None):
                        self.errors.append(f"{name} {mongo_id}: {attr} reference differs")
                if name == "orders":
                    if obj.works.count() != len(doc.get("works") or []) or \
                            obj.materials.count() != len(doc.get("materials") or []):
                        self.errors.append(f"orders {mongo_id}: works/materials count differs")
