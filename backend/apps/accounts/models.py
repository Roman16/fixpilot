import re
import time

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone


def logo_upload_to(instance, filename):
    safe = re.sub(r"[^\w.\-]", "_", filename)
    return f"logos/{instance.pk}/{int(time.time() * 1000)}-{safe}"


class UserManager(BaseUserManager):
    use_in_migrations = True

    def get_by_natural_key(self, email):
        return self.get(email__iexact=email)

    def _create(self, email, password, **extra):
        if not email:
            raise ValueError("Email is required")
        user = self.model(email=email.strip().lower(), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        return self._create(email, password, **extra)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField("email", unique=True)
    company_name = models.CharField("компанія", max_length=255, blank=True, default="")
    phone = models.CharField("телефон", max_length=50, blank=True, default="")
    address = models.CharField("адреса", max_length=500, blank=True, default="")
    logo = models.FileField("логотип", upload_to=logo_upload_to, max_length=500, blank=True, null=True)
    is_active = models.BooleanField("активний", default=True, help_text="Знімається при блокуванні.")
    is_staff = models.BooleanField("персонал", default=False)
    date_joined = models.DateTimeField("дата реєстрації", default=timezone.now)
    mongo_id = models.CharField(max_length=24, unique=True, null=True, blank=True, editable=False)

    objects = UserManager()
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = "користувач"
        verbose_name_plural = "користувачі"
        constraints = [models.UniqueConstraint(Lower("email"), name="accounts_user_email_ci_unique")]

    def __str__(self):
        return self.email
