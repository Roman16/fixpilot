from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import BaseUserCreationForm
from django.contrib.auth.forms import UserChangeForm as BaseUserChangeForm
from django.db.models import Count
from django.urls import path

from .models import User


class UserCreationForm(BaseUserCreationForm):
    class Meta(BaseUserCreationForm.Meta):
        model = User
        fields = ("email",)


class UserChangeForm(BaseUserChangeForm):
    class Meta(BaseUserChangeForm.Meta):
        model = User
        fields = "__all__"


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    form = UserChangeForm
    add_form = UserCreationForm
    ordering = ("-date_joined",)
    list_display = ("email", "company_name", "is_active", "last_login", "date_joined", "order_count")
    list_filter = ("is_active", "is_staff")
    search_fields = ("email", "company_name", "phone")
    readonly_fields = ("last_login", "date_joined", "mongo_id")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Профіль", {"fields": ("company_name", "phone", "address", "logo")}),
        ("Доступ", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Дати", {"fields": ("last_login", "date_joined", "mongo_id")}),
    )
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "password1", "password2")}),)
    actions = ["block_users", "unblock_users"]

    def get_urls(self):
        # Django's UserAdmin names this route "auth_user_password_change"; expose the app-labelled name too.
        extra = [path("<id>/password/", self.admin_site.admin_view(self.user_change_password),
                      name="accounts_user_password_change")]
        return extra + super().get_urls()

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_order_count=Count("orders", distinct=True))

    @admin.display(description="Замовлень", ordering="_order_count")
    def order_count(self, obj):
        return obj._order_count

    @admin.action(description="Заблокувати")
    def block_users(self, request, queryset):
        n = queryset.update(is_active=False)
        self.message_user(request, f"Заблоковано: {n}", messages.SUCCESS)

    @admin.action(description="Розблокувати")
    def unblock_users(self, request, queryset):
        n = queryset.update(is_active=True)
        self.message_user(request, f"Розблоковано: {n}", messages.SUCCESS)
