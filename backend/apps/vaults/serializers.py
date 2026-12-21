"""Serializers for Vault and VaultContribution preserving Express contracts."""
from rest_framework import serializers
from .models import Vault, VaultContribution


class VaultContributionSerializer(serializers.ModelSerializer):
    _id = serializers.CharField(source="id", read_only=True)
    vault = serializers.CharField(source="vault_id", read_only=True)
    amount = serializers.DecimalField(max_digits=14, decimal_places=2, coerce_to_string=False)
    createdAt = serializers.DateTimeField(source="created_at", read_only=True)

    class Meta:
        model = VaultContribution
        fields = ("_id", "vault", "amount", "note", "createdAt")


class VaultSerializer(serializers.ModelSerializer):
    _id = serializers.CharField(source="id", read_only=True)
    user = serializers.CharField(source="user_id", read_only=True)
    targetAmount = serializers.DecimalField(
        source="target_amount",
        max_digits=14,
        decimal_places=2,
        coerce_to_string=False,
    )
    currentAllocated = serializers.DecimalField(
        source="current_allocated",
        max_digits=14,
        decimal_places=2,
        coerce_to_string=False,
    )
    progressPercent = serializers.FloatField(source="progress_percent", read_only=True)
    createdAt = serializers.DateTimeField(source="created_at", read_only=True)
    updatedAt = serializers.DateTimeField(source="updated_at", read_only=True)

    class Meta:
        model = Vault
        fields = (
            "_id",
            "user",
            "name",
            "targetAmount",
            "description",
            "currentAllocated",
            "status",
            "progressPercent",
            "createdAt",
            "updatedAt",
        )

