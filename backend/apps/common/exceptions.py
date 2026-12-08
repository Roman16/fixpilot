import logging

from rest_framework import exceptions
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler
from rest_framework.views import set_rollback

logger = logging.getLogger(__name__)

UNAUTHORIZED = "Неавторизовано"
DEFAULT_SERVER_ERROR = "Сталась внутрішня помилка"


def first_message(detail):
    if isinstance(detail, dict):
        for value in detail.values():
            return first_message(value)
        return ""
    if isinstance(detail, (list, tuple)):
        for value in detail:
            return first_message(value)
        return ""
    return str(detail)


def exception_handler(exc, context):
    """Every error body is `{"message": "<Ukrainian text>"}`."""
    response = drf_exception_handler(exc, context)
    if response is None:
        logger.exception("Unhandled error", exc_info=exc)
        set_rollback()
        view = context.get("view")
        message = getattr(view, "server_error_message", DEFAULT_SERVER_ERROR)
        return Response({"message": message}, status=500)
    if isinstance(exc, (exceptions.NotAuthenticated, exceptions.AuthenticationFailed)):
        message = UNAUTHORIZED
    else:
        message = first_message(exc.detail) if hasattr(exc, "detail") else DEFAULT_SERVER_ERROR
    response.data = {"message": message}
    return response
