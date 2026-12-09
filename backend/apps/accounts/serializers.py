from PIL import Image, UnidentifiedImageError
from rest_framework import serializers

MAX_LOGO_BYTES = 5 * 1024 * 1024


class LogoField(serializers.FileField):
    """Accepts a PNG/JPEG/GIF/WEBP upload; checks the image header, not the full pixel data."""

    default_error_messages = {"invalid_image": "Завантажте коректне зображення.",
                              "too_big": "Файл занадто великий (максимум 5 МБ)."}

    def to_internal_value(self, data):
        file = super().to_internal_value(data)
        if file.size > MAX_LOGO_BYTES:
            self.fail("too_big")
        try:
            fmt = Image.open(file).format
        except (UnidentifiedImageError, OSError, SyntaxError):
            self.fail("invalid_image")
        finally:
            file.seek(0)
        if fmt not in {"PNG", "JPEG", "GIF", "WEBP"}:
            self.fail("invalid_image")
        return file


class LoginSerializer(serializers.Serializer):
    email = serializers.CharField()
    password = serializers.CharField(trim_whitespace=False)


class RegistrationSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(trim_whitespace=False)
    companyName = serializers.CharField(required=False, allow_blank=True, default="")


class ProfileUpdateSerializer(serializers.Serializer):
    companyName = serializers.CharField(required=False, allow_blank=True)
    email = serializers.EmailField(required=False)
    phone = serializers.CharField(required=False, allow_blank=True)
    address = serializers.CharField(required=False, allow_blank=True)
    logo = LogoField(required=False)
    removeLogo = serializers.CharField(required=False, allow_blank=True)
