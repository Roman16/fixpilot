from django.urls import path

from .views import clients, dashboard, employees, orders, payouts, share, templates, vehicles

urlpatterns = [
    path("clients", clients.ClientListView.as_view()),
    path("clients/<str:pk>", clients.ClientDetailView.as_view()),
    path("clients/<str:pk>/vehicles", clients.ClientVehicleListView.as_view()),
    path("clients/<str:pk>/vehicles/<str:vehicle_pk>", clients.ClientVehicleDetailView.as_view()),
    path("vehicles/<str:pk>", vehicles.VehicleDetailView.as_view()),
    path("vehicles/<str:pk>/share", share.VehicleShareView.as_view()),
    path("public/share/<path:token>", share.PublicShareView.as_view()),
    path("orders", orders.OrderListView.as_view()),
    path("orders/<str:pk>", orders.OrderDetailView.as_view()),
    path("orders/<str:pk>/duplicate", orders.OrderDuplicateView.as_view()),
    path("orders/<str:pk>/payments", orders.OrderPaymentListView.as_view()),
    path("orders/<str:pk>/payments/<str:payment_pk>", orders.OrderPaymentDetailView.as_view()),
    path("employees", employees.EmployeeListView.as_view()),
    path("employees/balance", employees.EmployeeBalanceView.as_view()),
    path("employees/<str:pk>", employees.EmployeeDetailView.as_view()),
    path("dashboard", dashboard.DashboardView.as_view()),
    path("payouts", payouts.PayoutCreateView.as_view()),
    path("service-templates", templates.ServiceTemplateView.as_view()),
]
