"""Normalized SplitCollection and SplitParticipant models for MySQL 8 InnoDB."""
from decimal import Decimal
from django.conf import settings
from django.db import models
from django.db.models import Q
from apps.common.models import BaseLedgerModel

VALID_PARTICIPANT_STATUSES = ["Paid", "Pending"]
PARTICIPANT_STATUS_CHOICES = [(s, s) for s in VALID_PARTICIPANT_STATUSES]


class SplitCollection(BaseLedgerModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="split_collections",
    )
    title = models.CharField(max_length=120, default="Split Collection")
    total_amount = models.DecimalField(max_digits=14, decimal_places=2)
    date = models.DateTimeField()

    class Meta:
        db_table = "ledgerflow_split_collections"
        ordering = ["-date", "-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(total_amount__gt=Decimal("0.00")),
                name="chk_split_total_positive",
            ),
        ]
        indexes = [
            models.Index(fields=["user", "-date"], name="idx_split_user_date"),
        ]

    def __str__(self):
        return f"{self.title} ({self.total_amount})"


class SplitParticipant(BaseLedgerModel):
    collection = models.ForeignKey(
        SplitCollection,
        on_delete=models.CASCADE,
        related_name="participants",
    )
    person = models.ForeignKey(
        "people.Person",
        on_delete=models.PROTECT,
        related_name="split_participations",
    )
    share_amount = models.DecimalField(max_digits=14, decimal_places=2)
    status = models.CharField(
        max_length=15,
        choices=PARTICIPANT_STATUS_CHOICES,
        default="Pending",
    )

    class Meta:
        db_table = "ledgerflow_split_participants"
        ordering = ["created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(share_amount__gte=Decimal("0.00")),
                name="chk_split_part_share_non_neg",
            ),
        ]
        indexes = [
            models.Index(fields=["collection", "status"], name="idx_spart_coll_status"),
            models.Index(fields=["person", "status"], name="idx_spart_person_status"),
        ]

    def __str__(self):
        return f"{self.person_id}: {self.share_amount} ({self.status})"

