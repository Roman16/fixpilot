from rest_framework.response import Response
from rest_framework.views import APIView

from apps.crm.services.dashboard import build_dashboard


class DashboardView(APIView):
    def get(self, request):
        self.server_error_message = "Сталась помилка при отриманні статистики"
        return Response(build_dashboard(request.user))
