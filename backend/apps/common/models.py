"""Shared base model and object-level permission utilities."""
import uuid
from django.db import models
from rest_framework import permissions


class BaseLedgerModel(models.Model):
    """Abstract base model providing UUID primary key, legacy MongoDB ObjectId
    mapping for idempotent migrations, and standard timestamps.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    legacy_mongo_id = models.CharField(
        max_length=64,
        null=True,
        blank=True,
        unique=True,
        db_index=True,
        help_text="Original MongoDB ObjectId preserved during migration.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class IsOwner(permissions.BasePermission):
    """Object-level permission guaranteeing strict per-user data isolation."""

    def has_object_permission(self, request, view, obj):
        return getattr(obj, "user_id", None) == getattr(request.user, "id", None)


def parse_uuid_or_none(value):
    """Return a valid UUID object if `value` is a valid UUID string, else None."""
    if not value:
        return None
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError, AttributeError):
        return None

