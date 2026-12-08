"""Fill an account with realistic demo data: `manage.py seed_demo --email you@example.com`.

Dev helper only. Adds clients, vehicles, employees, orders (new / completed / archived) and one payout.
Refuses to run on an account that already has clients unless --force is given. Nothing is ever deleted.
"""
import random
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.crm.models import Client, Employee, Order, OrderMaterial, OrderWork, Vehicle
from apps.crm.services.payouts import create_payouts

CLIENTS = [
    ("Олександр Коваленко", "0734564753", "постійний клієнт", [("Honda", "CB500F", "2019", "AA1234KA", 18200)]),
    ("Ірина Мельник", "0671234567", "", [("Yamaha", "MT-07", "2021", "KA5521BH", 9400)]),
    ("Дмитро Шевченко", "0509876543", "дзвонити після 18:00", [("BMW", "R1250GS", "2020", "AA7788CX", 31500),
                                                                ("Suzuki", "DR-Z400", "2012", "AI0912KT", 22800)]),
    ("Андрій Бондаренко", "0931112233", "", [("Kawasaki", "Z900", "2018", "BC3344AA", 27100)]),
    ("Марія Ткаченко", "0997654321", "скутер для роботи", [("Piaggio", "Liberty 125", "2016", "AA9090HH", 14300)]),
    ("Сергій Кравченко", "0638887766", "", [("Ducati", "Monster 821", "2017", "KA1100TT", 24900)]),
    ("Олена Лисенко", "0962223344", "перша візитація влітку", [("KTM", "390 Duke", "2022", "AA4455MM", 5200)]),
    ("Віктор Попов", "0505550011", "", [("Harley-Davidson", "Sportster 883", "2014", "AX7766EE", 38700)]),
]
EMPLOYEES = [("Ярослав Гринько", "0501000001", "Механік", 40), ("Андрій Савчук", "0501000002", "Моторист", 35),
             ("Максим Руденко", "0501000003", "Електрик", 30)]

WORKS = [("Заміна моторного масла", 300), ("Заміна масляного фільтра", 200), ("Заміна повітряного фільтра", 250),
         ("Заміна свічок запалювання", 500), ("Регулювання клапанів", 2800), ("Заміна гальмівних колодок", 600),
         ("Заміна гальмівної рідини", 350), ("Діагностика двигуна", 400), ("Чистка карбюратора", 800),
         ("Заміна ланцюга та зірок", 1500), ("Регулювання ланцюга", 150), ("Заміна акумулятора", 200)]
MATERIALS = [("Масло 10W-40 (1 л)", 350), ("Масляний фільтр", 220), ("Повітряний фільтр", 480),
             ("Свічка запалювання", 190), ("Колодки гальмівні (передні)", 900), ("Гальмівна рідина DOT 4", 260),
             ("Ланцюг DID 520", 2100), ("Акумулятор 12V 9Ah", 1900), ("Мастило для ланцюга", 220)]


class Command(BaseCommand):
    help = "Fill an account with demo clients, vehicles, employees, orders and a payout (dev only)."

    def add_arguments(self, parser):
        parser.add_argument("--email", help="account to fill (default: the only non-superuser, if exactly one)")
        parser.add_argument("--orders", type=int, default=24)
        parser.add_argument("--force", action="store_true", help="run even if the account already has clients")
        parser.add_argument("--seed", type=int, default=7)

    def handle(self, *args, **o):
        user = self._user(o["email"])
        if Client.objects.filter(user=user).count() > 1 and not o["force"]:
            raise CommandError(f"{user.email} already has clients; pass --force to add demo data anyway")
        rnd = random.Random(o["seed"])
        now = timezone.now()

        with transaction.atomic():
            employees = list(Employee.objects.filter(user=user))
            have = {e.name for e in employees}
            for name, phone, role, rate in EMPLOYEES:
                if name not in have:
                    employees.append(Employee.objects.create(user=user, name=name, phone=phone, role=role,
                                                             commission_rate=Decimal(rate)))
            pairs = []
            for name, phone, comment, vehicles in CLIENTS:
                # phone is unique per user: reuse a client that already has this number
                client, _ = Client.objects.get_or_create(user=user, phone=phone,
                                                         defaults={"name": name, "comment": comment})
                for brand, model, year, plate, mileage in vehicles:
                    v = Vehicle.objects.create(user=user, client=client, brand=brand, model=model, year=year,
                                               plate=plate, mileage=mileage, vin=f"JH2{rnd.randrange(10**13, 10**14)}")
                    pairs.append((client, v))

            last = Order.objects.filter(user=user).order_by("-order_number").values_list("order_number", flat=True)
            number = (last[0] if last else 0)
            total = o["orders"]
            for i in range(total):
                number += 1
                client, v = rnd.choice(pairs)
                age_days = int((total - i) * 90 / total) + rnd.randint(0, 2)
                created = now - timedelta(days=age_days, hours=rnd.randint(0, 8))
                recent = i >= total - 4
                status = Order.NEW if recent else rnd.choices([Order.COMPLETED, Order.ARCHIVED], [3, 2])[0]
                mileage = (v.mileage or 0) + rnd.randint(50, 900)
                order = Order.objects.create(user=user, client=client, vehicle=v, mileage=mileage,
                                             order_number=number, status=status,
                                             closed_at=None if status == Order.NEW else created + timedelta(
                                                 days=rnd.randint(0, 3)))
                Order.objects.filter(pk=order.pk).update(created_at=created, updated_at=created)
                for pos, (name, price) in enumerate(rnd.sample(WORKS, rnd.randint(1, 3))):
                    OrderWork.objects.create(order=order, position=pos, name=name, price=Decimal(price),
                                             employee=rnd.choice(employees))
                for pos, (name, price) in enumerate(rnd.sample(MATERIALS, rnd.randint(0, 3))):
                    OrderMaterial.objects.create(order=order, position=pos, name=name, price=Decimal(price),
                                                 count=Decimal(rnd.choice([1, 1, 2, 4])))
                Client.objects.filter(pk=client.pk).update(visit_at=created)
                if mileage > (v.mileage or 0):
                    Vehicle.objects.filter(pk=v.pk).update(mileage=mileage)
                    v.mileage = mileage

            # Pay out some of the completed work, then leave a few completed orders unpaid so a balance exists.
            unpaid = Order.objects.filter(user=user, status=Order.COMPLETED).order_by("created_at")
            keep = list(unpaid.values_list("pk", flat=True))[-3:]
            Order.objects.filter(pk__in=keep).update(status="__hold__")
            payouts = create_payouts(user)
            Order.objects.filter(pk__in=keep).update(status=Order.COMPLETED)

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {user.email}: {len(CLIENTS)} clients, {len(pairs)} vehicles, {len(employees)} employees, "
            f"{total} orders, {len(payouts)} payout(s)."))

    def _user(self, email):
        if email:
            try:
                return User.objects.get(email__iexact=email)
            except User.DoesNotExist:
                raise CommandError(f"No user with email {email}")
        users = list(User.objects.filter(is_superuser=False))
        if len(users) != 1:
            raise CommandError("Pass --email: there are %d candidate accounts" % len(users))
        return users[0]
