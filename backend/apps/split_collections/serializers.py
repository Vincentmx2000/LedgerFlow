"""Serializers and equal-split / sum-validation helpers for SplitCollection."""
from decimal import Decimal, ROUND_DOWN
from rest_framework import serializers

from apps.common.models import parse_uuid_or_none
from apps.common.parsers import parse_decimal, parse_iso_datetime
from apps.people.models import Person
from apps.people.serializers import PersonSplitSummarySerializer
from .models import SplitCollection, SplitParticipant


class SplitParticipantSerializer(serializers.ModelSerializer):
    _id = serializers.CharField(source="id", read_only=True)
    person = PersonSplitSummarySerializer(read_only=True)
    shareAmount = serializers.DecimalField(
        source="share_amount",
        max_digits=14,
        decimal_places=2,
        coerce_to_string=False,
    )

    class Meta:
        model = SplitParticipant
        fields = ("_id", "person", "shareAmount", "status")


class SplitCollectionSerializer(serializers.ModelSerializer):
    _id = serializers.CharField(source="id", read_only=True)
    user = serializers.CharField(source="user_id", read_only=True)
    totalAmount = serializers.DecimalField(
        source="total_amount",
        max_digits=14,
        decimal_places=2,
        coerce_to_string=False,
    )
    participants = SplitParticipantSerializer(many=True, read_only=True)
    createdAt = serializers.DateTimeField(source="created_at", read_only=True)
    updatedAt = serializers.DateTimeField(source="updated_at", read_only=True)

    class Meta:
        model = SplitCollection
        fields = (
            "_id",
            "user",
            "title",
            "totalAmount",
            "date",
            "participants",
            "createdAt",
            "updatedAt",
        )


def compute_equal_shares(total: Decimal, count: int) -> list[Decimal]:
    """Divide `total` equally into `count` exact cent shares, assigning remainder cents to index 0."""
    base = (total / Decimal(count)).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
    remainder = total - (base * count)
    return [base + remainder if idx == 0 else base for idx in range(count)]


def validate_split_collection_payload(data, user):
    total = parse_decimal(data.get("totalAmount"))
    if total is None or total <= Decimal("0.00"):
        return None, "Please provide a valid total amount greater than 0"

    raw_participants = data.get("participants")
    if not isinstance(raw_participants, list) or len(raw_participants) == 0:
        return None, "Please provide at least one participant with a share amount"

    raw_date = data.get("date")
    collection_date = parse_iso_datetime(raw_date, default_now=not raw_date)
    if collection_date is None:
        return None, "Please provide a valid date"

    raw_title = (data.get("title") or "").strip()
    title = raw_title if raw_title else "Split Collection"
    if len(title) > 120:
        return None, "Title cannot exceed 120 characters"

    split_mode = str(data.get("splitMode") or "").strip().lower()
    equal_shares = None
    if split_mode == "equal":
        equal_shares = compute_equal_shares(total, len(raw_participants))

    participants = []
    share_sum = Decimal("0.00")
    for idx, item in enumerate(raw_participants):
        if not isinstance(item, dict):
            return None, f"Participant #{idx + 1} is invalid"

        raw_person = item.get("person")
        if isinstance(raw_person, dict):
            raw_person = raw_person.get("_id") or raw_person.get("id")
        person_uid = parse_uuid_or_none(raw_person)
        person = Person.objects.filter(id=person_uid, user=user).first() if person_uid else None
        if not person:
            return None, f"Participant #{idx + 1} must have a valid person belonging to your account"

        if equal_shares is not None and item.get("shareAmount") in (None, ""):
            share = equal_shares[idx]
        else:
            share = parse_decimal(item.get("shareAmount"))
            if share is None or share < Decimal("0.00"):
                return None, f"Participant #{idx + 1} must have a valid share amount (>= 0)"

        status_val = "Paid" if item.get("status") == "Paid" else "Pending"
        share_sum += share
        participants.append(
            {
                "person": person,
                "share_amount": share,
                "status": status_val,
            }
        )

    # Validate split shares balance against totalAmount using exact Decimal math
    diff = abs(share_sum - total)
    if diff > Decimal("0.01"):
        return (
            None,
            f"Participant shares sum ({share_sum:.2f}) must equal the total amount ({total:.2f}). Difference: {diff:.2f}",
        )

    return (
        {
            "title": title,
            "total_amount": total,
            "date": collection_date,
            "participants": participants,
        },
        None,
    )

