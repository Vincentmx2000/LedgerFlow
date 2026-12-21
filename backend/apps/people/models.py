"""Models for Contacts (Person) and Custom Roles (Role)."""
import re
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from apps.common.models import BaseLedgerModel

DEFAULT_ROLES = ["Customer", "Supplier", "Staff", "Vendor", "Consultant"]

VALID_GROUPS = [
    ("No Group", "No Group"),
    ("Family", "Family"),
    ("Friends", "Friends"),
    ("Clients", "Clients"),
    ("Vendors", "Vendors"),
    ("Staff", "Staff"),
    ("Consultants", "Consultants"),
]
VALID_GROUP_NAMES = [g[0] for g in VALID_GROUPS]


def validate_ten_digit_phone(value):
    digits = re.sub(r"\D", "", str(value or ""))
    if len(digits) != 10:
        raise ValidationError("Phone number is required and must be exactly 10 digits")


class Role(BaseLedgerModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="custom_roles",
    )
    name = models.CharField(max_length=30)
    normalized_name = models.CharField(max_length=30, editable=False, db_index=True)

    class Meta:
        db_table = "ledgerflow_roles"
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "normalized_name"],
                name="uniq_role_user_normalized_name",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "created_at"], name="idx_roles_user_created"),
        ]

    def clean(self):
        self.name = (self.name or "").strip()
        if len(self.name) < 2 or len(self.name) > 30:
            raise ValidationError({"name": "Role name must be between 2 and 30 characters"})
        self.normalized_name = self.name.lower()

    def save(self, *args, **kwargs):
        self.name = (self.name or "").strip()
        self.normalized_name = self.name.lower()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.user_id})"


class Person(BaseLedgerModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="people",
    )
    name = models.CharField(max_length=100)
    role = models.CharField(max_length=30, default="Customer")
    company_name = models.CharField(max_length=150, blank=True, default="")
    phone = models.CharField(max_length=15, validators=[validate_ten_digit_phone])
    email = models.EmailField(max_length=191, blank=True, default="")
    group = models.CharField(max_length=30, choices=VALID_GROUPS, default="No Group")
    address = models.CharField(max_length=300, blank=True, default="")

    class Meta:
        db_table = "ledgerflow_people"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "role", "group"], name="idx_people_user_role_grp"),
            models.Index(fields=["user", "name"], name="idx_people_user_name"),
            models.Index(fields=["user", "created_at"], name="idx_people_user_created"),
        ]

    def save(self, *args, **kwargs):
        self.name = (self.name or "").strip()
        self.role = (self.role or "Customer").strip()
        self.company_name = (self.company_name or "").strip()
        self.phone = re.sub(r"\D", "", str(self.phone or ""))
        self.email = (self.email or "").strip().lower()
        self.address = (self.address or "").strip()
        if self.group not in VALID_GROUP_NAMES:
            self.group = "No Group"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.role})"

