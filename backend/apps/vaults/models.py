"""Vault and VaultContribution models with exact Decimal amounts and DB constraints."""
from decimal import Decimal
from django.conf import settings
from django.db import models
from django.db.models import Q
from apps.common.models import BaseLedgerModel

VALID_VAULT_STATUSES = ["In Progress", "Target Met", "Claimed"]
VAULT_STATUS_CHOICES = [(s, s) for s in VALID_VAULT_STATUSES]


class Vault(BaseLedgerModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="vaults",
    )
    name = models.CharField(max_length=100)
    target_amount = models.DecimalField(max_digits=14, decimal_places=2)
    description = models.TextField(blank=True, default="")
    current_allocated = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    status = models.CharField(
        max_length=20,
        choices=VAULT_STATUS_CHOICES,
        default="In Progress",
    )

    class Meta:
        db_table = "ledgerflow_vaults"
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(target_amount__gt=Decimal("0.00")),
                name="chk_vault_target_positive",
            ),
            models.CheckConstraint(
                condition=Q(current_allocated__gte=Decimal("0.00")),
                name="chk_vault_allocated_non_negative",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "status", "-created_at"], name="idx_vaults_user_status_dt"),
        ]

    @property
    def progress_percent(self) -> float:
        if self.target_amount <= Decimal("0.00"):
            return 0.0
        pct = (self.current_allocated / self.target_amount) * Decimal("100")
        return float(min(Decimal("100.00"), pct.quantize(Decimal("0.01"))))

    def __str__(self):
        return f"{self.name} ({self.current_allocated}/{self.target_amount})"


class VaultContribution(BaseLedgerModel):
    """Audit trail of every cash deposit/allocation made to a savings vault."""

    vault = models.ForeignKey(
        Vault,
        on_delete=models.CASCADE,
        related_name="contributions",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="vault_contributions",
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    note = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "ledgerflow_vault_contributions"
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=Decimal("0.00")),
                name="chk_vault_contrib_positive",
            ),
        ]
        indexes = [
            models.Index(fields=["vault", "-created_at"], name="idx_vcontrib_vault_dt"),
            models.Index(fields=["user", "-created_at"], name="idx_vcontrib_user_dt"),
        ]

    def __str__(self):
        return f"+{self.amount} to {self.vault_id}"

