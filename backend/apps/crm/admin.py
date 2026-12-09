from django.contrib import admin

from .models import Client, Employee, Order, OrderMaterial, OrderWork, Payment, Payout, ServiceTemplate, Vehicle


class VehicleInline(admin.TabularInline):
    model = Vehicle
    extra = 0
    fields = ("brand", "model", "year", "mileage", "plate", "vin", "user")
    raw_id_fields = ("user",)


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0


class OrderWorkInline(admin.TabularInline):
    model = OrderWork
    extra = 0
    raw_id_fields = ("employee", "payout")


class OrderMaterialInline(admin.TabularInline):
    model = OrderMaterial
    extra = 0


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "user", "visit_at", "created_at")
    list_filter = ("user",)
    search_fields = ("name", "phone", "user__email")
    raw_id_fields = ("user",)
    inlines = [VehicleInline]


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ("brand", "model", "plate", "client", "user", "mileage")
    list_filter = ("user",)
    search_fields = ("brand", "model", "plate", "vin", "client__name", "user__email")
    raw_id_fields = ("user", "client")


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "role", "commission_rate", "user")
    list_filter = ("user",)
    search_fields = ("name", "phone", "user__email")
    raw_id_fields = ("user",)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "user", "client", "vehicle", "status", "created_at", "closed_at")
    list_filter = ("user", "status")
    search_fields = ("client__name", "client__phone", "vehicle__plate", "vehicle__brand", "user__email")
    raw_id_fields = ("user", "client", "vehicle")
    inlines = [OrderWorkInline, OrderMaterialInline, PaymentInline]


@admin.register(Payout)
class PayoutAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "employee", "total_amount", "total_commission", "created_at")
    list_filter = ("user",)
    search_fields = ("employee__name", "user__email")
    raw_id_fields = ("user", "employee", "orders")


@admin.register(ServiceTemplate)
class ServiceTemplateAdmin(admin.ModelAdmin):
    list_display = ("user", "updated_at")
    list_filter = ("user",)
    search_fields = ("user__email",)
    raw_id_fields = ("user",)
