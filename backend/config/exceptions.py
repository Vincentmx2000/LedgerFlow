"""
Custom DRF exception handler returning consistent LedgerFlow JSON envelopes:
{ "success": false, "message": "...", "errors": ... }
"""
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from rest_framework import status
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler


def _extract_message(data, fallback="Request failed"):
    if isinstance(data, str):
        return data
    if isinstance(data, list) and data:
        return _extract_message(data[0], fallback)
    if isinstance(data, dict):
        if "message" in data and isinstance(data["message"], str):
            return data["message"]
        if "detail" in data:
            return _extract_message(data["detail"], fallback)
        if "non_field_errors" in data:
            return _extract_message(data["non_field_errors"], fallback)
        for _, value in data.items():
            msg = _extract_message(value, fallback)
            if msg:
                return msg
    return fallback


def ledgerflow_exception_handler(exc, context):
    if isinstance(exc, DjangoValidationError):
        detail = exc.message_dict if hasattr(exc, "message_dict") else exc.messages
        exc = DRFValidationError(detail=detail)

    response = exception_handler(exc, context)

    if response is not None:
        raw_data = response.data
        message = _extract_message(raw_data, fallback="An error occurred")
        if (
            response.status_code == status.HTTP_401_UNAUTHORIZED
            and message == "Authentication credentials were not provided."
        ):
            message = "Not authorized, no bearer token provided"
        elif (
            response.status_code == status.HTTP_401_UNAUTHORIZED
            and "token" in message.lower()
        ):
            message = "Not authorized, token failed verification"

        payload = {
            "success": False,
            "message": message,
        }
        if isinstance(raw_data, dict) and any(
            k not in ("detail", "message", "success") for k in raw_data
        ):
            payload["errors"] = raw_data
        response.data = payload
        return response

    if isinstance(exc, IntegrityError):
        return Response(
            {
                "success": False,
                "message": "A database integrity constraint was violated.",
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    return None

