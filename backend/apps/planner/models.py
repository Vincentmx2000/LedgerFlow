"""PaymentPlan model with exact Decimal amounts, DB constraints, and indexes."""
from decimal import Decimal
from django.conf import settings
from django.db import models
from django.db.models import Q
from apps.common.models import BaseLedgerModel

VALID_ACTIVITY_TYPES = ["Payment", "Collection", "Expense", "Other"]
ACTIVITY_TYPE_CHOICES = [(t, t) for t in VALID_ACTIVITY_TYPES]

VALID_PLAN_STATUSES = ["Upcoming", "Completed"]
PLAN_STATUS_CHOICES = [(s, s) for s in VALID_PLAN_STATUSES]


class PaymentPlan(BaseLedgerModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="payment_plans",
    )
    activity_type = models.CharField(max_length=20, choices=ACTIVITY_TYPE_CHOICES)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    scheduled_date = models.DateTimeField()
    party = models.ForeignKey(
        "people.Person",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payment_plans",
    )
    notes = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=PLAN_STATUS_CHOICES,
        default="Upcoming",
    )

    class Meta:
        db_table = "ledgerflow_payment_plans"
        ordering = ["scheduled_date", "-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=Decimal("0.00")),
                name="chk_plan_amount_positive",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "status", "scheduled_date"], name="idx_plans_user_status_dt"),
            models.Index(fields=["user", "activity_type", "scheduled_date"], name="idx_plans_user_type_dt"),
        ]

    def __str__(self):
        return f"{self.activity_type} {self.amount} ({self.status})"

