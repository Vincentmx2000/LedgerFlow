"""Custom User model preserving LedgerFlow authentication and currency preferences."""
import uuid
from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.db import models


class UserManager(BaseUserManager):
    def create_user(self, email, name, password=None, currency="INR", **extra_fields):
        if not email:
            raise ValueError("Please provide an email address")
        if not name:
            raise ValueError("Please provide your full name")
        email = self.normalize_email(email).strip().lower()
        currency = (currency or "INR").strip().upper()[:3]
        user = self.model(
            email=email,
            name=name.strip(),
            currency=currency,
            **extra_fields,
        )
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, email, name="Administrator", password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        if not extra_fields.get("is_staff"):
            raise ValueError("Superuser must have is_staff=True.")
        if not extra_fields.get("is_superuser"):
            raise ValueError("Superuser must have is_superuser=True.")
        return self.create_user(email=email, name=name, password=password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    legacy_mongo_id = models.CharField(
        max_length=64,
        null=True,
        blank=True,
        unique=True,
        db_index=True,
        help_text="Original MongoDB ObjectId preserved during migration.",
    )
    name = models.CharField(max_length=60)
    email = models.EmailField(max_length=191, unique=True, db_index=True)
    currency = models.CharField(max_length=3, default="INR")
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name"]

    class Meta:
        db_table = "ledgerflow_users"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["email"], name="idx_users_email"),
        ]

    def save(self, *args, **kwargs):
        if self.email:
            self.email = self.email.strip().lower()
        if self.name:
            self.name = self.name.strip()
        if self.currency:
            self.currency = self.currency.strip().upper()[:3]
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} <{self.email}>"

