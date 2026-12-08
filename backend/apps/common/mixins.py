from django.http import Http404
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView


class UserScopedMixin:
    """Every query is filtered by the authenticated user: foreign objects are simply 404."""

    model = None
    not_found_message = "Не знайдено"

    def get_queryset(self):
        return self.model.objects.filter(user=self.request.user)

    def get_owned(self, pk, queryset=None):
        qs = self.get_queryset() if queryset is None else queryset
        try:
            return qs.get(pk=int(pk))
        except (ValueError, OverflowError, self.model.DoesNotExist):
            raise NotFound(self.not_found_message)


class PublicAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
