import datetime as dt

import jwt
from django.conf import settings
from django.contrib.auth.models import update_last_login
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.mixins import PublicAPIView

from .models import User
from .serializers import LoginSerializer, ProfileUpdateSerializer, RegistrationSerializer

COOKIE_MAX_AGE = 30 * 24 * 3600


def make_token(user):
    payload = {"id": str(user.pk), "email": user.email,
               "exp": dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=COOKIE_MAX_AGE)}
    return jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")


def set_auth_cookie(response, user):
    response.set_cookie("token", make_token(user), max_age=COOKIE_MAX_AGE, httponly=True, path="/",
                        samesite="Lax", secure=settings.COOKIE_SECURE)


def file_url(request, file_field):
    """Absolute URL of a stored file; '' when empty. Imported legacy URLs are returned as is."""
    if not file_field or not file_field.name:
        return ""
    if file_field.name.startswith(("http://", "https://")):
        return file_field.name
    return request.build_absolute_uri(file_field.url)


def profile_dict(request, user):
    return {"id": str(user.pk), "companyName": user.company_name, "email": user.email, "phone": user.phone,
            "address": user.address, "logo": file_url(request, user.logo)}


class LoginView(PublicAPIView):
    server_error_message = "Сталась помилка при вході"

    def post(self, request):
        s = LoginSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        user = User.objects.filter(email__iexact=s.validated_data["email"].strip()).first()
        if user is None or not user.check_password(s.validated_data["password"]):
            return Response({"message": "Невірний email або пароль"}, status=status.HTTP_401_UNAUTHORIZED)
        if not user.is_active:
            return Response({"message": "Обліковий запис заблоковано"}, status=status.HTTP_403_FORBIDDEN)
        update_last_login(None, user)
        response = Response({"message": "Logged in", "data": {"id": str(user.pk), "email": user.email}})
        set_auth_cookie(response, user)
        return response


class RegistrationView(PublicAPIView):
    server_error_message = "Сталась помилка при реєстрації"

    def post(self, request):
        s = RegistrationSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        email = s.validated_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            return Response({"message": "Такий email уже зареєстровано", "error": "Duplicate email"},
                            status=status.HTTP_400_BAD_REQUEST)
        user = User.objects.create_user(email=email, password=s.validated_data["password"],
                                        company_name=s.validated_data["companyName"])
        response = Response({"message": "User registered and logged in",
                             "data": {"id": str(user.pk), "email": user.email}}, status=status.HTTP_201_CREATED)
        set_auth_cookie(response, user)
        return response


class LogoutView(PublicAPIView):
    def post(self, request):
        response = Response({"message": "Logged out"})
        response.set_cookie("token", "", max_age=0, httponly=True, path="/", samesite="Lax",
                            secure=settings.COOKIE_SECURE)
        return response


class ProfileView(APIView):
    server_error_message = "Сталась помилка при роботі з профілем"

    def get(self, request):
        return Response(profile_dict(request, request.user))

    def patch(self, request):
        user = request.user
        s = ProfileUpdateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        data = s.validated_data
        if "email" in data:
            email = data["email"].strip().lower()
            if User.objects.filter(email__iexact=email).exclude(pk=user.pk).exists():
                raise ValidationError("Такий email уже зайнятий")
            user.email = email
        for key, attr in (("companyName", "company_name"), ("phone", "phone"), ("address", "address")):
            if key in data:
                setattr(user, attr, data[key])

        old_logo = user.logo.name if user.logo else None
        new_file = data.get("logo")
        if new_file is not None:
            user.logo.save(new_file.name, new_file, save=False)
        elif str(data.get("removeLogo", "")).lower() == "true":
            user.logo = None
        user.save()
        if old_logo and old_logo != (user.logo.name if user.logo else None):
            if not old_logo.startswith(("http://", "https://")):
                user.logo.storage.delete(old_logo)
        return Response(profile_dict(request, user))
