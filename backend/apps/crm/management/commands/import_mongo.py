from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.models import User
from apps.crm import models as m
from apps.crm.migration import files, loader, transform as t


class DryRun(Exception):
    pass


class Command(BaseCommand):
    help = "Import all MongoDB collections into an empty database in one transaction."

    def add_arguments(self, parser):
        parser.add_argument("--skip-files", action="store_true", help="keep old logo URLs, do not copy files")
        parser.add_argument("--dry-run", action="store_true", help="import, report, then roll back")

    def handle(self, *args, **options):
        if any(model.objects.exists() for model in (User, m.Client, m.Vehicle, m.Employee, m.Order,
                                                    m.Payout, m.ServiceTemplate)):
            raise CommandError("The database is not empty; import_mongo only runs on an empty database.")
        source = loader.get_source(options)
        report = []
        try:
            with transaction.atomic():
                counts = self.run_import(source, report, options)
                if options["dry_run"]:
                    raise DryRun
        except DryRun:
            self.stdout.write("Dry run: everything rolled back.")
        for name, n in counts.items():
            self.stdout.write(f"{name}: {n}")
        self.stdout.write(f"Problems reported: {len(report)}")
        for line in report:
            self.stdout.write("  " + line)

    def run_import(self, source, report, options):
        ids = {k: {} for k in ("users", "clients", "vehicles", "employees", "orders", "payouts")}
        counts = {}

        # users
        seen = set()
        for doc in source.get("users", []):
            fields = t.user_fields(doc, report)
            if fields["email"] in seen:
                raise CommandError(f"Duplicate email {fields['email']!r} (user {fields['mongo_id']})")
            seen.add(fields["email"])
            logo = fields.pop("logo")
            user = User(**fields)
            if logo:
                user.logo.name = logo  # old URL is kept unless the file is copied below
            user.save()
            if logo and not options["skip_files"]:
                try:
                    files.copy_logo(user, logo)
                    user.save(update_fields=["logo"])
                except Exception as exc:  # noqa: BLE001 - reported, old URL stays
                    user.logo.name = logo
                    report.append(f"user {fields['mongo_id']}: logo copy failed ({exc}); old URL kept")
            ids["users"][t.oid(doc["_id"])] = user
        counts["users"] = len(ids["users"])

        def owner(doc, what):
            user = ids["users"].get(t.oid(doc.get("userId")))
            if user is None:
                report.append(f"{what} {t.oid(doc['_id'])}: user {t.oid(doc.get('userId'))} missing, skipped")
            return user

        # clients
        for doc in source.get("clients", []):
            user = owner(doc, "client")
            if user:
                ids["clients"][t.oid(doc["_id"])] = m.Client.objects.create(user=user, **t.client_fields(doc, report))
        counts["clients"] = len(ids["clients"])

        # vehicles (client missing -> skipped)
        for doc in source.get("vehicles", []):
            user, client = owner(doc, "vehicle"), ids["clients"].get(t.oid(doc.get("clientId")))
            if user and client is None:
                report.append(f"vehicle {t.oid(doc['_id'])}: client {t.oid(doc.get('clientId'))} missing, "
                              "skipped (its share link stops working)")
            if user and client:
                ids["vehicles"][t.oid(doc["_id"])] = m.Vehicle.objects.create(
                    user=user, client=client, **t.vehicle_fields(doc, report))
        counts["vehicles"] = len(ids["vehicles"])

        # employees
        for doc in source.get("employees", []):
            user = owner(doc, "employee")
            if user:
                ids["employees"][t.oid(doc["_id"])] = m.Employee.objects.create(
                    user=user, **t.employee_fields(doc, report))
        counts["employees"] = len(ids["employees"])

        # orders (lines are created after payouts so works can link to them)
        pending_lines = []
        for doc in source.get("orders", []):
            user = owner(doc, "order")
            if not user:
                continue
            client, vehicle = ids["clients"].get(t.oid(doc.get("clientId"))), \
                ids["vehicles"].get(t.oid(doc.get("vehicleId")))
            oid = t.oid(doc["_id"])
            if client is None or vehicle is None:
                report.append(f"order {oid}: client or vehicle missing, imported with null reference")
            order = m.Order.objects.create(user=user, client=client, vehicle=vehicle, **t.order_fields(doc, report))
            ids["orders"][oid] = order
            pending_lines.append((order, doc))
        counts["orders"] = len(ids["orders"])

        # payouts (+ M2M)
        for doc in source.get("payouts", []):
            user = owner(doc, "payout")
            if not user:
                continue
            employee = ids["employees"].get(t.oid(doc.get("employeeId")))
            payout = m.Payout.objects.create(user=user, employee=employee, **t.payout_fields(doc, report))
            linked = [ids["orders"].get(t.oid(o)) for o in doc.get("orders") or []]
            if any(o is None for o in linked):
                report.append(f"payout {t.oid(doc['_id'])}: some orders are missing, link skipped")
            payout.orders.set([o for o in linked if o])
            ids["payouts"][t.oid(doc["_id"])] = payout
        counts["payouts"] = len(ids["payouts"])

        # works and materials
        works, materials = [], []
        for order, doc in pending_lines:
            oid = t.oid(doc["_id"])
            for i, w in enumerate(doc.get("works") or []):
                employee = ids["employees"].get(t.oid(w.get("employeeId")))
                if w.get("employeeId") and employee is None:
                    report.append(f"order {oid}: work {i} employee {t.oid(w['employeeId'])} unknown, set to null")
                payout = ids["payouts"].get(t.oid(w.get("payoutId")))
                if w.get("payoutId") and payout is None:
                    report.append(f"order {oid}: work {i} payout {t.oid(w['payoutId'])} unknown, set to null")
                works.append(m.OrderWork(order=order, employee=employee, payout=payout, **t.work_fields(w, i)))
            for i, mat in enumerate(doc.get("materials") or []):
                materials.append(m.OrderMaterial(order=order, **t.material_fields(mat, i, oid, report)))
        m.OrderWork.objects.bulk_create(works)
        m.OrderMaterial.objects.bulk_create(materials)
        counts["works"], counts["materials"] = len(works), len(materials)

        # service templates
        n = 0
        for doc in source.get("servicetemplates", []):
            user = owner(doc, "service template")
            if user:
                m.ServiceTemplate.objects.create(user=user, **t.template_fields(doc, report))
                n += 1
        counts["servicetemplates"] = n
        return counts
