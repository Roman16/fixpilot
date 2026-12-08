from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.mixins import UserScopedMixin
from apps.crm.models import Vehicle
from apps.crm.serializers import VehicleSerializer, vehicle_dict


class VehicleDetailView(UserScopedMixin, APIView):
    model = Vehicle
    not_found_message = "ТЗ не знайдено або оновлення не вдалося"
    server_error_message = "Сталась помилка при оновленні ТЗ"

    def patch(self, request, pk):
        vehicle = self.get_owned(pk)
        s = VehicleSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        for key, value in s.validated_data.items():
            setattr(vehicle, key, value)
        vehicle.save()
        return Response(vehicle_dict(vehicle))
