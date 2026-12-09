"""factory_boy factories. Models are referenced by "app.Model" strings so importing this module
never needs Django apps to be loaded."""
import itertools

import factory

PASSWORD = "S3cret-pass!"
_seq = itertools.count(1)


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "accounts.User"
        skip_postgeneration_save = True

    email = factory.Sequence(lambda n: f"user{n}@example.com")
    company_name = factory.Sequence(lambda n: f"СТО {n}")
    is_active = True

    @factory.post_generation
    def password(self, create, extracted, **kwargs):
        self.set_password(extracted or PASSWORD)
        if create:
            self.save()


class ClientFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "crm.Client"

    user = factory.SubFactory(UserFactory)
    name = factory.Sequence(lambda n: f"Клієнт {n}")
    phone = factory.Sequence(lambda n: f"+38050{n:07d}")
    comment = ""


class VehicleFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "crm.Vehicle"

    user = factory.SelfAttribute("client.user")
    client = factory.SubFactory(ClientFactory)
    brand = "Honda"
    model = "CBR600"
    year = "2015"
    mileage = None
    plate = factory.Sequence(lambda n: f"AA{n:04d}BB")
    vin = ""


class EmployeeFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "crm.Employee"

    user = factory.SubFactory(UserFactory)
    name = factory.Sequence(lambda n: f"Майстер {n}")
    phone = factory.Sequence(lambda n: f"+38067{n:07d}")
    role = "mechanic"
    commission_rate = 10


class OrderFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "crm.Order"

    user = factory.SubFactory(UserFactory)
    client = factory.SubFactory(ClientFactory, user=factory.SelfAttribute("..user"))
    vehicle = factory.SubFactory(VehicleFactory, client=factory.SelfAttribute("..client"),
                                 user=factory.SelfAttribute("..user"))
    mileage = None
    order_number = factory.Sequence(lambda n: n + 1)
    status = "new"
    closed_at = None


def add_work(order, name="Робота", price=100, employee=None, payout=None, position=None):
    from apps.crm.models import OrderWork
    if position is None:
        position = order.works.count()
    return OrderWork.objects.create(order=order, position=position, name=name, price=price,
                                    employee=employee, payout=payout)


def add_material(order, name="Матеріал", price=50, count=1, position=None):
    from apps.crm.models import OrderMaterial
    if position is None:
        position = order.materials.count()
    return OrderMaterial.objects.create(order=order, position=position, name=name, price=price,
                                        count=count)


def make_order(user, *, client=None, vehicle=None, status="new", works=(), materials=(), **extra):
    """works: iterable of (name, price, employee_or_None); materials: iterable of (name, price, count)."""
    kwargs = dict(user=user, status=status, **extra)
    if client is not None:
        kwargs["client"] = client
        if vehicle is None:
            vehicle = VehicleFactory(client=client)
    if vehicle is not None:
        kwargs["vehicle"] = vehicle
        kwargs.setdefault("client", vehicle.client)
    order = OrderFactory(**kwargs)
    for i, (name, price, emp) in enumerate(works):
        add_work(order, name, price, emp, position=i)
    for i, (name, price, count) in enumerate(materials):
        add_material(order, name, price, count, position=i)
    return order


class PayoutFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = "crm.Payout"

    user = factory.SubFactory(UserFactory)
    employee = factory.SubFactory(EmployeeFactory, user=factory.SelfAttribute("..user"))
    total_amount = 1000
    total_commission = 100
    commission = 10
