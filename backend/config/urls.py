from django.contrib import admin
from django.urls import include, path

from apps.reports.views import reports_view

admin.site.site_header = "FixPilot — адміністрування"
admin.site.site_title = "FixPilot"
admin.site.index_title = "Керування даними"

urlpatterns = [
    path("admin/reports/", admin.site.admin_view(reports_view), name="admin_reports"),
    path("admin/", admin.site.urls),
    path("api/", include("apps.accounts.urls")),
    path("api/", include("apps.crm.urls")),
]
