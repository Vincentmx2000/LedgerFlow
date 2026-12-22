"""Dashboard financial summary service strictly scoped to the authenticated user."""
from decimal import Decimal
from django.db.models import Count, Sum
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.people.models import Person
from apps.planner.models import PaymentPlan
from apps.split_collections.models import SplitCollection, SplitParticipant
from apps.transactions.models import INFLOW_TYPES, OUTFLOW_TYPES, Transaction
from apps.transactions.serializers import TransactionSerializer
from apps.vaults.models import Vault

ZERO = Decimal("0.00")


def _money(val):
    return (val if val is not None else ZERO).quantize(ZERO)


def build_dashboard_summary(user):
    # Transactions aggregation using exact Decimal sums
    tx_qs = Transaction.objects.filter(user=user)
    tx_breakdown_rows = tx_qs.values("type").annotate(total=Sum("amount"), count=Count("id"))

    by_type = {t: {"total": ZERO, "count": 0} for t in (*INFLOW_TYPES, *OUTFLOW_TYPES)}
    for row in tx_breakdown_rows:
        t = row["type"]
        if t in by_type:
            by_type[t] = {
                "total": row["total"] or ZERO,
                "count": row["count"],
            }

    total_income = sum((by_type[t]["total"] for t in INFLOW_TYPES), ZERO)
    total_expenses = sum((by_type[t]["total"] for t in OUTFLOW_TYPES), ZERO)
    net_balance = total_income - total_expenses
    total_tx_count = sum(v["count"] for v in by_type.values())

    recent_transactions = TransactionSerializer(
        tx_qs.select_related("party").order_by("-date", "-created_at")[:5],
        many=True,
    ).data

    # People summary
    people_count = Person.objects.filter(user=user).count()

    # Vaults summary
    vault_qs = Vault.objects.filter(user=user)
    vault_agg = vault_qs.aggregate(
        total_allocated=Sum("current_allocated"),
        total_target=Sum("target_amount"),
        count=Count("id"),
    )
    total_allocated = vault_agg["total_allocated"] or ZERO
    total_target = vault_agg["total_target"] or ZERO
    vault_progress = (
        min(Decimal("100.00"), (total_allocated / total_target * Decimal("100")).quantize(ZERO))
        if total_target > ZERO
        else ZERO
    )
    vault_status_counts = {
        row["status"]: row["count"]
        for row in vault_qs.values("status").annotate(count=Count("id"))
    }

    # Split collections summary
    split_qs = SplitCollection.objects.filter(user=user)
    part_qs = SplitParticipant.objects.filter(collection__user=user)
    total_split_amount = split_qs.aggregate(total=Sum("total_amount"))["total"] or ZERO
    split_paid = part_qs.filter(status="Paid").aggregate(total=Sum("share_amount"))["total"] or ZERO
    split_pending = part_qs.filter(status="Pending").aggregate(total=Sum("share_amount"))["total"] or ZERO

    # Planner summary
    plan_qs = PaymentPlan.objects.filter(user=user)
    upcoming_qs = plan_qs.filter(status="Upcoming")
    completed_qs = plan_qs.filter(status="Completed")

    return {
        "currency": user.currency,
        "transactions": {
            "count": total_tx_count,
            "totalIncome": _money(total_income),
            "totalExpenses": _money(total_expenses),
            "netFlow": _money(net_balance),
            "totalVolume": _money(total_income + total_expenses),
            "breakdown": {
                k: {"total": _money(v["total"]), "count": v["count"]}
                for k, v in by_type.items()
            },
            "recent": recent_transactions,
        },
        "people": {
            "count": people_count,
        },
        "vaults": {
            "count": vault_agg["count"] or 0,
            "totalAllocated": _money(total_allocated),
            "totalTarget": _money(total_target),
            "accomplishmentPercent": _money(vault_progress),
            "inProgressCount": vault_status_counts.get("In Progress", 0),
            "targetMetCount": vault_status_counts.get("Target Met", 0),
            "claimedCount": vault_status_counts.get("Claimed", 0),
        },
        "splitCollections": {
            "count": split_qs.count(),
            "totalAmount": _money(total_split_amount),
            "totalCollected": _money(split_paid),
            "totalPending": _money(split_pending),
        },
        "planner": {
            "upcomingCount": upcoming_qs.count(),
            "upcomingTotal": _money(upcoming_qs.aggregate(total=Sum("amount"))["total"]),
            "completedCount": completed_qs.count(),
            "completedTotal": _money(completed_qs.aggregate(total=Sum("amount"))["total"]),
        },
    }


class DashboardSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        summary = build_dashboard_summary(request.user)
        return Response(
            {
                "success": True,
                "data": summary,
            },
            status=status.HTTP_200_OK,
        )

