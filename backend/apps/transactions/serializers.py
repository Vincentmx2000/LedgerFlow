"""Serializer and validator for Transaction endpoints."""
from decimal import Decimal
from rest_framework import serializers

from apps.common.models import parse_uuid_or_none
from apps.common.parsers import parse_decimal, parse_iso_datetime
from apps.people.models import Person
from apps.people.serializers import PersonSummarySerializer
from .models import Transaction, VALID_TRANSACTION_TYPES


class TransactionSerializer(serializers.ModelSerializer):
    _id = serializers.CharField(source="id", read_only=True)
    user = serializers.CharField(source="user_id", read_only=True)
    party = PersonSummarySerializer(read_only=True)
    amount = serializers.DecimalField(max_digits=14, decimal_places=2, coerce_to_string=False)
    createdAt = serializers.DateTimeField(source="created_at", read_only=True)
    updatedAt = serializers.DateTimeField(source="updated_at", read_only=True)

    class Meta:
        model = Transaction
        fields = (
            "_id",
            "user",
            "type",
            "party",
            "amount",
            "date",
            "notes",
            "createdAt",
            "updatedAt",
        )


def validate_transaction_payload(data, user, partial=False):
    errors = {}
    cleaned = {}

    if "type" in data or not partial:
        tx_type = data.get("type")
        if not tx_type or tx_type not in VALID_TRANSACTION_TYPES:
            errors["type"] = f"Please specify a valid transaction type: {', '.join(VALID_TRANSACTION_TYPES)}"
        else:
            cleaned["type"] = tx_type

    if "amount" in data or not partial:
        amt = parse_decimal(data.get("amount"))
        if amt is None or amt <= Decimal("0.00"):
            errors["amount"] = "Please provide a valid amount greater than 0"
        else:
            cleaned["amount"] = amt

    if "date" in data or not partial:
        if "date" in data and data.get("date"):
            tx_date = parse_iso_datetime(data.get("date"))
            if tx_date is None:
                errors["date"] = "Please provide a valid date"
            else:
                cleaned["date"] = tx_date
        elif not partial:
            cleaned["date"] = parse_iso_datetime(None, default_now=True)

    if "party" in data:
        raw_party = data.get("party")
        if isinstance(raw_party, dict):
            raw_party = raw_party.get("_id") or raw_party.get("id")
        if not raw_party or str(raw_party).strip() in ("", "none", "null"):
            cleaned["party"] = None
        else:
            party_uid = parse_uuid_or_none(raw_party)
            person = Person.objects.filter(id=party_uid, user=user).first() if party_uid else None
            if not person:
                errors["party"] = "Selected contact was not found or does not belong to your account"
            else:
                cleaned["party"] = person

    if "notes" in data:
        cleaned["notes"] = str(data.get("notes") or "").strip()

    return cleaned, errors

