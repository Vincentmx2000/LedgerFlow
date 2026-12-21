"""Transaction model with exact Decimal storage, DB constraints, and indexes."""
from decimal import Decimal
from django.conf import settings
from django.db import models
from django.db.models import Q
from apps.common.models import BaseLedgerModel

VALID_TRANSACTION_TYPES = ["Sale", "Purchase", "Payment", "Receipt", "Expense"]
INFLOW_TYPES = ["Sale", "Receipt"]
OUTFLOW_TYPES = ["Purchase", "Payment", "Expense"]

TRANSACTION_TYPE_CHOICES = [(t, t) for t in VALID_TRANSACTION_TYPES]


class Transaction(BaseLedgerModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="transactions",
    )
    type = models.CharField(max_length=20, choices=TRANSACTION_TYPE_CHOICES)
    party = models.ForeignKey(
        "people.Person",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    date = models.DateTimeField()
    notes = models.TextField(blank=True, default="")

    class Meta:
        db_table = "ledgerflow_transactions"
        ordering = ["-date", "-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=Decimal("0.00")),
                name="chk_tx_amount_positive",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "type", "-date"], name="idx_tx_user_type_date"),
            models.Index(fields=["user", "-date"], name="idx_tx_user_date"),
            models.Index(fields=["user", "party"], name="idx_tx_user_party"),
        ]

    def __str__(self):
        return f"{self.type} {self.amount} ({self.user_id})"

