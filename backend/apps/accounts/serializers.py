"""Serializers for authentication and user profile endpoints."""
from rest_framework import serializers
from .models import User


class UserSerializer(serializers.ModelSerializer):
    """Express-compatible user representation."""

    _id = serializers.CharField(source="id", read_only=True)
    createdAt = serializers.DateTimeField(source="created_at", read_only=True)
    updatedAt = serializers.DateTimeField(source="updated_at", read_only=True)

    class Meta:
        model = User
        fields = ("_id", "name", "email", "currency", "createdAt", "updatedAt")
        read_only_fields = ("_id", "email", "createdAt", "updatedAt")


class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=60, allow_blank=False, trim_whitespace=True)
    email = serializers.EmailField(max_length=191)
    password = serializers.CharField(write_only=True, min_length=6, trim_whitespace=False)
    currency = serializers.CharField(max_length=3, required=False, default="INR")

    def validate_email(self, value):
        clean_email = value.strip().lower()
        if User.objects.filter(email=clean_email).exists():
            raise serializers.ValidationError("An account with this email address already exists")
        return clean_email

    def validate_currency(self, value):
        cleaned = (value or "INR").strip().upper()
        if len(cleaned) != 3 or not cleaned.isalpha():
            raise serializers.ValidationError("Currency must be a valid 3-letter ISO code")
        return cleaned

    def create(self, validated_data):
        return User.objects.create_user(
            name=validated_data["name"],
            email=validated_data["email"],
            password=validated_data["password"],
            currency=validated_data.get("currency", "INR"),
        )


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_email(self, value):
        return value.strip().lower()


class UpdateProfileSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=60, required=False, allow_blank=False, trim_whitespace=True)
    currency = serializers.CharField(max_length=3, required=False)

    def validate_currency(self, value):
        cleaned = value.strip().upper()
        if len(cleaned) != 3 or not cleaned.isalpha():
            raise serializers.ValidationError("Currency must be a valid 3-letter ISO code")
        return cleaned

