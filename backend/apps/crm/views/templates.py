from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.crm.models import ServiceTemplate
from apps.crm.serializers import ServiceTemplateSerializer, template_dict


class ServiceTemplateView(APIView):
    server_error_message = "Сталась помилка при роботі з шаблонами"

    def get(self, request):
        template = ServiceTemplate.objects.filter(user=request.user).first()
        if template is None:
            return Response({"works": [], "materials": [], "packages": []})
        return Response(template_dict(template))

    def put(self, request):
        if not isinstance(request.data, dict):
            raise ValidationError("Некоректні дані шаблону")
        s = ServiceTemplateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        data = {k: list(v) for k, v in s.validated_data.items()}
        template, _ = ServiceTemplate.objects.update_or_create(user=request.user, defaults=data)
        return Response(template_dict(template))
