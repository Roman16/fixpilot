import secrets

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone


def generate_share_token():
    return secrets.token_hex(16)


class UpdatedAtField(models.DateTimeField):
    """Set to now on every update, but a value given on insert is kept (data import preserves it)."""

    def pre_save(self, model_instance, add):
        if add and getattr(model_instance, self.attname, None):
            return getattr(model_instance, self.attname)
        value = timezone.now()
        setattr(model_instance, self.attname, value)
        return value


class BaseModel(models.Model):
    created_at = models.DateTimeField("створено", default=timezone.now)
    updated_at = UpdatedAtField("оновлено", default=timezone.now)
    mongo_id = models.CharField(max_length=24, unique=True, null=True, blank=True, editable=False)

    class Meta:
        abstract = True


class Client(BaseModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="clients",
                             verbose_name="користувач")
    name = models.CharField("ім'я", max_length=255)
    phone = models.CharField("телефон", max_length=50, blank=True, default="")
    comment = models.TextField("коментар", blank=True, default="")
    visit_at = models.DateTimeField("останній візит", null=True, blank=True)

    class Meta:
        verbose_name = "клієнт"
        verbose_name_plural = "клієнти"
        constraints = [models.UniqueConstraint(fields=["user", "phone"], condition=~Q(phone=""),
                                               name="crm_client_user_phone_unique")]

    def __str__(self):
        return self.name


class Vehicle(BaseModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="vehicles",
                             verbose_name="користувач")
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="vehicles", verbose_name="клієнт")
    brand = models.CharField("марка", max_length=100)
    model = models.CharField("модель", max_length=100)
    year = models.CharField("рік", max_length=10, blank=True, default="")
    mileage = models.IntegerField("пробіг", null=True, blank=True)
    plate = models.CharField("номер", max_length=30, blank=True, default="")
    vin = models.CharField("VIN", max_length=50, blank=True, default="")
    share_token = models.CharField(max_length=32, unique=True, null=True, blank=True,
                                   default=generate_share_token)

    class Meta:
        verbose_name = "транспортний засіб"
        verbose_name_plural = "транспортні засоби"

    def __str__(self):
        return f"{self.brand} {self.model} {self.plate}".strip()


class Employee(BaseModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="employees",
                             verbose_name="користувач")
    name = models.CharField("ім'я", max_length=255)
    phone = models.CharField("телефон", max_length=50, blank=True, default="")
    role = models.CharField("посада", max_length=100, blank=True, default="")
    commission_rate = models.DecimalField("комісія, %", max_digits=5, decimal_places=2, null=True, blank=True)

    class Meta:
        verbose_name = "працівник"
        verbose_name_plural = "працівники"
        constraints = [models.UniqueConstraint(fields=["user", "phone"], condition=~Q(phone=""),
                                               name="crm_employee_user_phone_unique")]

    def __str__(self):
        return self.name


class Order(BaseModel):
    NEW, COMPLETED, ARCHIVED = "new", "completed", "archived"
    STATUS_CHOICES = [(NEW, "Нове"), (COMPLETED, "Виконане"), (ARCHIVED, "Архів")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="orders",
                             verbose_name="користувач")
    client = models.ForeignKey(Client, on_delete=models.CASCADE, null=True, blank=True, related_name="orders",
                               verbose_name="клієнт")
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, null=True, blank=True, related_name="orders",
                                verbose_name="ТЗ")
    mileage = models.IntegerField("пробіг", null=True, blank=True)
    order_number = models.IntegerField("номер замовлення", default=0)
    status = models.CharField("статус", max_length=20, choices=STATUS_CHOICES, default=NEW)
    closed_at = models.DateTimeField("закрито", null=True, blank=True)

    class Meta:
        verbose_name = "замовлення"
        verbose_name_plural = "замовлення"
        indexes = [models.Index(fields=["user", "created_at"], name="crm_order_user_created_idx")]

    def __str__(self):
        return f"№{self.order_number}"


class Payout(BaseModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="payouts",
                             verbose_name="користувач")
    employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name="payouts", verbose_name="працівник")
    total_amount = models.DecimalField("сума робіт", max_digits=12, decimal_places=2, default=0)
    total_commission = models.DecimalField("виплата", max_digits=12, decimal_places=2, default=0)
    commission = models.DecimalField("ставка, %", max_digits=5, decimal_places=2, default=0)
    orders = models.ManyToManyField(Order, related_name="payouts", blank=True, verbose_name="замовлення")

    class Meta:
        verbose_name = "виплата"
        verbose_name_plural = "виплати"

    def __str__(self):
        return f"Виплата {self.pk}"


class OrderWork(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="works")
    position = models.PositiveIntegerField(default=0)
    name = models.CharField("назва", max_length=500, blank=True, default="")
    price = models.DecimalField("ціна", max_digits=12, decimal_places=2, default=0)
    employee = models.ForeignKey(Employee, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name="works", verbose_name="працівник")
    payout = models.ForeignKey(Payout, on_delete=models.SET_NULL, null=True, blank=True, related_name="works",
                               verbose_name="виплата")

    class Meta:
        ordering = ["position", "id"]
        verbose_name = "робота"
        verbose_name_plural = "роботи"


class OrderMaterial(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="materials")
    position = models.PositiveIntegerField(default=0)
    name = models.CharField("назва", max_length=500, blank=True, default="")
    price = models.DecimalField("ціна", max_digits=12, decimal_places=2, default=0)
    count = models.DecimalField("кількість", max_digits=10, decimal_places=3, default=1)

    class Meta:
        ordering = ["position", "id"]
        verbose_name = "матеріал"
        verbose_name_plural = "матеріали"


class Payment(models.Model):
    CASH, CARD, TRANSFER = "cash", "card", "transfer"
    METHOD_CHOICES = [(CASH, "Готівка"), (CARD, "Картка"), (TRANSFER, "Переказ")]

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="payments")
    amount = models.DecimalField("сума", max_digits=12, decimal_places=2)
    method = models.CharField("спосіб", max_length=20, choices=METHOD_CHOICES, default=CASH)
    created_at = models.DateTimeField("створено", default=timezone.now)

    class Meta:
        ordering = ["created_at", "id"]
        verbose_name = "оплата"
        verbose_name_plural = "оплати"

    def __str__(self):
        return f"{self.amount} ({self.get_method_display()})"


class ServiceTemplate(BaseModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name="service_template", verbose_name="користувач")
    works = models.JSONField(default=list, blank=True)
    materials = models.JSONField(default=list, blank=True)
    packages = models.JSONField(default=list, blank=True)

    class Meta:
        verbose_name = "шаблон послуг"
        verbose_name_plural = "шаблони послуг"

    def __str__(self):
        return f"Шаблон {self.user_id}"
