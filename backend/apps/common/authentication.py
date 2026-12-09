import jwt
from django.conf import settings
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from apps.accounts.models import User

UNAUTHORIZED = "Неавторизовано"


class CookieJWTAuthentication(BaseAuthentication):
    """Reads a HS256 JWT `{id, email, exp}` from the `token` cookie. Any failure is a 401."""

    def authenticate(self, request):
        token = request.COOKIES.get("token")
        if not token:
            return None  # IsAuthenticated then answers 401 thanks to authenticate_header
        try:
            payload = jwt.decode(token, settings.JWT_SECRET, algorithms=["HS256"])
            user = User.objects.get(pk=int(payload["id"]))
        except (jwt.PyJWTError, KeyError, TypeError, ValueError, OverflowError, User.DoesNotExist):
            raise AuthenticationFailed(UNAUTHORIZED)
        if not user.is_active:
            raise AuthenticationFailed(UNAUTHORIZED)
        return user, token

    def authenticate_header(self, request):
        return 'Cookie realm="api"'
