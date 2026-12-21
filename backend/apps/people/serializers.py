"""Serializers for People and Roles preserving exact Express JSON contracts."""
import re
from rest_framework import serializers
from .models import DEFAULT_ROLES, VALID_GROUP_NAMES, Person, Role


class RoleSerializer(serializers.ModelSerializer):
    _id = serializers.CharField(source="id", read_only=True)
    user = serializers.CharField(source="user_id", read_only=True)
    createdAt = serializers.DateTimeField(source="created_at", read_only=True)
    updatedAt = serializers.DateTimeField(source="updated_at", read_only=True)

    class Meta:
        model = Role
        fields = ("_id", "user", "name", "createdAt", "updatedAt")


class PersonSummarySerializer(serializers.ModelSerializer):
    """Compact representation used when populating `party` in Transaction/Plan."""

    _id = serializers.CharField(source="id", read_only=True)
    type = serializers.CharField(source="role", read_only=True)
    mobile = serializers.CharField(source="phone", read_only=True)

    class Meta:
        model = Person
        fields = ("_id", "name", "type", "mobile")


class PersonSplitSummarySerializer(serializers.ModelSerializer):
    """Compact representation used when populating `participants.person` in SplitCollection."""

    _id = serializers.CharField(source="id", read_only=True)
    type = serializers.CharField(source="role", read_only=True)
    mobile = serializers.CharField(source="phone", read_only=True)

    class Meta:
        model = Person
        fields = ("_id", "name", "mobile", "type", "address")


class PersonSerializer(serializers.ModelSerializer):
    _id = serializers.CharField(source="id", read_only=True)
    user = serializers.CharField(source="user_id", read_only=True)
    type = serializers.CharField(source="role", read_only=True)
    companyName = serializers.CharField(source="company_name", allow_blank=True, required=False, default="")
    mobile = serializers.CharField(source="phone", read_only=True)
    createdAt = serializers.DateTimeField(source="created_at", read_only=True)
    updatedAt = serializers.DateTimeField(source="updated_at", read_only=True)

    class Meta:
        model = Person
        fields = (
            "_id",
            "user",
            "name",
            "role",
            "type",
            "companyName",
            "phone",
            "mobile",
            "email",
            "group",
            "address",
            "createdAt",
            "updatedAt",
        )


def validate_person_payload(data, partial=False):
    """Validate and normalize person create/update payload accepting Express aliases (`type`, `mobile`)."""
    errors = {}
    cleaned = {}

    # Name
    if "name" in data or not partial:
        raw_name = (data.get("name") or "").strip() if data.get("name") is not None else ""
        if not raw_name:
            errors["name"] = "Full Name is required" if not partial else "Full Name cannot be empty"
        elif len(raw_name) > 100:
            errors["name"] = "Name cannot exceed 100 characters"
        else:
            cleaned["name"] = raw_name

    # Role / Type alias
    if "role" in data or "type" in data or not partial:
        raw_role = data.get("role") if "role" in data else data.get("type")
        if raw_role is None and not partial:
            raw_role = "Customer"
        role_str = str(raw_role or "").strip()
        if len(role_str) < 2 or len(role_str) > 30:
            errors["role"] = "Role is required and must be between 2 and 30 characters"
        else:
            cleaned["role"] = role_str

    # Company Name
    if "companyName" in data or "company_name" in data:
        raw_co = data.get("companyName") if "companyName" in data else data.get("company_name")
        co_str = str(raw_co or "").strip()
        if len(co_str) > 150:
            errors["companyName"] = "Company name cannot exceed 150 characters"
        else:
            cleaned["company_name"] = co_str

    # Phone / Mobile alias
    if "phone" in data or "mobile" in data or not partial:
        raw_phone = data.get("phone") if "phone" in data else data.get("mobile")
        digits = re.sub(r"\D", "", str(raw_phone or ""))
        if len(digits) != 10:
            errors["phone"] = "Phone number is required and must be exactly 10 digits"
        else:
            cleaned["phone"] = digits

    # Email (optional)
    if "email" in data:
        raw_email = str(data.get("email") or "").strip().lower()
        if raw_email and not re.match(r"^[^\s@]+@[^\s@]+\.[^\s@]+$", raw_email):
            errors["email"] = "Please provide a valid email address format (e.g. name@example.com)"
        else:
            cleaned["email"] = raw_email

    # Group
    if "group" in data or not partial:
        raw_group = data.get("group")
        cleaned["group"] = raw_group if raw_group in VALID_GROUP_NAMES else "No Group"

    # Address
    if "address" in data:
        raw_addr = str(data.get("address") or "").strip()
        if len(raw_addr) > 300:
            errors["address"] = "Address cannot exceed 300 characters"
        else:
            cleaned["address"] = raw_addr

    return cleaned, errors


def validate_role_name(raw_name, user, exclude_role_id=None):
    trimmed = str(raw_name or "").strip()
    if not trimmed:
        return None, "Role name cannot be empty"
    if len(trimmed) < 2 or len(trimmed) > 30:
        return None, "Role name must be between 2 and 30 characters"
    if any(d.lower() == trimmed.lower() for d in DEFAULT_ROLES):
        return None, "This role already exists."
    qs = Role.objects.filter(user=user, normalized_name=trimmed.lower())
    if exclude_role_id:
        qs = qs.exclude(id=exclude_role_id)
    if qs.exists():
        return None, "This role already exists."
    return trimmed, None

