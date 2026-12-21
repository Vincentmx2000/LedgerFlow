"""Serializer and validator for PaymentPlan endpoints."""
from decimal import Decimal
from rest_framework import serializers

from apps.common.models import parse_uuid_or_none
from apps.common.parsers import parse_decimal, parse_iso_datetime
from apps.people.models import Person
from apps.people.serializers import PersonSummarySerializer
from .models import PaymentPlan, VALID_ACTIVITY_TYPES, VALID_PLAN_STATUSES


class PaymentPlanSerializer(serializers.ModelSerializer):
    _id = serializers.CharField(source="id", read_only=True)
    user = serializers.CharField(source="user_id", read_only=True)
    activityType = serializers.CharField(source="activity_type")
    amount = serializers.DecimalField(max_digits=14, decimal_places=2, coerce_to_string=False)
    scheduledDate = serializers.DateTimeField(source="scheduled_date")
    party = PersonSummarySerializer(read_only=True)
    createdAt = serializers.DateTimeField(source="created_at", read_only=True)
    updatedAt = serializers.DateTimeField(source="updated_at", read_only=True)

    class Meta:
        model = PaymentPlan
        fields = (
            "_id",
            "user",
            "activityType",
            "amount",
            "scheduledDate",
            "party",
            "notes",
            "status",
            "createdAt",
            "updatedAt",
        )


def validate_plan_payload(data, user, partial=False):
    errors = {}
    cleaned = {}

    if "activityType" in data or not partial:
        atype = data.get("activityType")
        if not atype or atype not in VALID_ACTIVITY_TYPES:
            errors["activityType"] = (
                f"Please specify a valid activity type: {', '.join(VALID_ACTIVITY_TYPES)}"
            )
        else:
            cleaned["activity_type"] = atype

    if "amount" in data or not partial:
        amt = parse_decimal(data.get("amount"))
        if amt is None or amt <= Decimal("0.00"):
            errors["amount"] = "Please provide a valid amount greater than 0"
        else:
            cleaned["amount"] = amt

    if "scheduledDate" in data or not partial:
        raw_date = data.get("scheduledDate")
        if raw_date:
            dt = parse_iso_datetime(raw_date)
            if dt is None:
                errors["scheduledDate"] = "Please provide a valid scheduled date"
            else:
                cleaned["scheduled_date"] = dt
        elif not partial:
            cleaned["scheduled_date"] = parse_iso_datetime(None, default_now=True)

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

    if "status" in data:
        st = data.get("status")
        if st not in VALID_PLAN_STATUSES:
            errors["status"] = f"Status must be one of: {', '.join(VALID_PLAN_STATUSES)}"
        else:
            cleaned["status"] = st
    elif not partial:
        cleaned["status"] = "Upcoming"

    return cleaned, errors

