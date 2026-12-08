from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.crm.serializers import payout_dict
from apps.crm.services.payouts import create_payouts


class PayoutCreateView(APIView):
    server_error_message = "Помилка масової виплати"

    def post(self, request):
        payouts = create_payouts(request.user)
        if not payouts:
            raise ValidationError("Немає замовлень для виплати")
        return Response({"payouts": [payout_dict(p) for p in payouts]}, status=status.HTTP_201_CREATED)
