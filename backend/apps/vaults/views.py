"""Views for Savings Vaults with atomic balance updates and contribution logs."""
from decimal import Decimal
from django.db import transaction
from django.db.models import F, Q
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.models import parse_uuid_or_none
from apps.common.parsers import parse_decimal
from .models import Vault, VaultContribution
from .serializers import VaultContributionSerializer, VaultSerializer


class VaultListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        status_filter = request.query_params.get("status")
        search = (request.query_params.get("search") or "").strip()

        # Normalize any invalid Claimed vaults where allocated < target
        Vault.objects.filter(
            user=request.user,
            status="Claimed",
            current_allocated__lt=F("target_amount"),
        ).update(status="In Progress")

        qs = Vault.objects.filter(user=request.user)
        if status_filter and status_filter != "All":
            qs = qs.filter(status=status_filter)
        if search:
            qs = qs.filter(Q(name__icontains=search) | Q(description__icontains=search))

        qs = qs.order_by("-created_at")
        data = VaultSerializer(qs, many=True).data
        return Response(
            {
                "success": True,
                "count": len(data),
                "data": data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        raw_name = (request.data.get("name") or "").strip()
        if not raw_name:
            return Response(
                {"success": False, "message": "Please provide a vault name"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if len(raw_name) > 100:
            return Response(
                {"success": False, "message": "Vault name cannot exceed 100 characters"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        target = parse_decimal(request.data.get("targetAmount"))
        if target is None or target <= Decimal("0.00"):
            return Response(
                {"success": False, "message": "Please provide a target amount greater than 0"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        raw_alloc = request.data.get("currentAllocated")
        if raw_alloc is None:
            raw_alloc = request.data.get("initialAllocated", 0)
        allocated = parse_decimal(raw_alloc, default=Decimal("0.00"))
        if allocated is None or allocated < Decimal("0.00"):
            return Response(
                {"success": False, "message": "Allocated amount cannot be negative"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        description = str(request.data.get("description") or "").strip()
        initial_status = "Target Met" if allocated >= target else "In Progress"

        with transaction.atomic():
            vault = Vault.objects.create(
                user=request.user,
                name=raw_name,
                target_amount=target,
                description=description,
                current_allocated=allocated,
                status=initial_status,
            )
            if allocated > Decimal("0.00"):
                VaultContribution.objects.create(
                    vault=vault,
                    user=request.user,
                    amount=allocated,
                    note="Initial allocation",
                )

        return Response(
            {
                "success": True,
                "message": f"Vault '{vault.name}' created successfully",
                "data": VaultSerializer(vault).data,
            },
            status=status.HTTP_201_CREATED,
        )


class VaultDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_object(self, request, pk):
        uid = parse_uuid_or_none(pk)
        if not uid:
            return None
        return Vault.objects.filter(id=uid, user=request.user).first()

    def get(self, request, pk):
        vault = self._get_object(request, pk)
        if not vault:
            return Response(
                {"success": False, "message": "Vault not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        payload = VaultSerializer(vault).data
        payload["contributions"] = VaultContributionSerializer(
            vault.contributions.all()[:50], many=True
        ).data
        return Response({"success": True, "data": payload}, status=status.HTTP_200_OK)

    def _update(self, request, pk):
        uid = parse_uuid_or_none(pk)
        if not uid:
            return Response(
                {"success": False, "message": "Vault not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        with transaction.atomic():
            vault = Vault.objects.select_for_update().filter(id=uid, user=request.user).first()
            if not vault:
                return Response(
                    {"success": False, "message": "Vault not found"},
                    status=status.HTTP_404_NOT_FOUND,
                )

            if "name" in request.data:
                new_name = str(request.data.get("name") or "").strip()
                if not new_name:
                    return Response(
                        {"success": False, "message": "Vault name cannot be empty"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                if len(new_name) > 100:
                    return Response(
                        {"success": False, "message": "Vault name cannot exceed 100 characters"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                vault.name = new_name

            if "description" in request.data:
                vault.description = str(request.data.get("description") or "").strip()

            if "targetAmount" in request.data:
                new_target = parse_decimal(request.data.get("targetAmount"))
                if new_target is None or new_target <= Decimal("0.00"):
                    return Response(
                        {"success": False, "message": "Target amount must be greater than 0"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                vault.target_amount = new_target
                if vault.status != "Claimed":
                    vault.status = (
                        "Target Met"
                        if vault.current_allocated >= vault.target_amount
                        else "In Progress"
                    )
                elif vault.current_allocated < vault.target_amount:
                    vault.status = "In Progress"

            vault.save()

        return Response(
            {
                "success": True,
                "message": "Vault updated successfully",
                "data": VaultSerializer(vault).data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, pk):
        return self._update(request, pk)

    def patch(self, request, pk):
        return self._update(request, pk)

    def delete(self, request, pk):
        vault = self._get_object(request, pk)
        if not vault:
            return Response(
                {"success": False, "message": "Vault not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        vault.delete()
        return Response(
            {"success": True, "message": "Vault deleted successfully"},
            status=status.HTTP_200_OK,
        )


class VaultAddCashView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        uid = parse_uuid_or_none(pk)
        if not uid:
            return Response(
                {"success": False, "message": "Vault not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        amount = parse_decimal(request.data.get("amount"))
        if amount is None or amount <= Decimal("0.00"):
            return Response(
                {
                    "success": False,
                    "message": "Please provide a valid cash allocation amount greater than 0",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        note = str(request.data.get("note") or "").strip()[:255]

        with transaction.atomic():
            vault = Vault.objects.select_for_update().filter(id=uid, user=request.user).first()
            if not vault:
                return Response(
                    {"success": False, "message": "Vault not found"},
                    status=status.HTTP_404_NOT_FOUND,
                )

            if vault.status == "Claimed":
                return Response(
                    {"success": False, "message": "Cannot add cash to a claimed vault"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            vault.current_allocated = (vault.current_allocated or Decimal("0.00")) + amount
            if vault.current_allocated >= vault.target_amount and vault.status == "In Progress":
                vault.status = "Target Met"
            vault.save()

            VaultContribution.objects.create(
                vault=vault,
                user=request.user,
                amount=amount,
                note=note or "Cash allocation",
            )

        return Response(
            {
                "success": True,
                "message": f"Added funds to '{vault.name}' successfully",
                "data": VaultSerializer(vault).data,
            },
            status=status.HTTP_200_OK,
        )


class VaultClaimView(APIView):
    permission_classes = [IsAuthenticated]

    def _claim(self, request, pk):
        uid = parse_uuid_or_none(pk)
        if not uid:
            return Response(
                {"success": False, "message": "Vault not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        with transaction.atomic():
            vault = Vault.objects.select_for_update().filter(id=uid, user=request.user).first()
            if not vault:
                return Response(
                    {"success": False, "message": "Vault not found"},
                    status=status.HTTP_404_NOT_FOUND,
                )

            if vault.current_allocated < vault.target_amount:
                return Response(
                    {
                        "success": False,
                        "message": "Vault can only be claimed after the target amount is reached.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if vault.status == "Claimed":
                return Response(
                    {"success": False, "message": "Vault is already claimed."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            vault.status = "Claimed"
            vault.save(update_fields=["status", "updated_at"])

        return Response(
            {
                "success": True,
                "message": f"Vault '{vault.name}' marked as Claimed",
                "data": VaultSerializer(vault).data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, pk):
        return self._claim(request, pk)

    def patch(self, request, pk):
        return self._claim(request, pk)


class VaultContributionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        uid = parse_uuid_or_none(pk)
        vault = Vault.objects.filter(id=uid, user=request.user).first() if uid else None
        if not vault:
            return Response(
                {"success": False, "message": "Vault not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        qs = vault.contributions.all().order_by("-created_at")
        data = VaultContributionSerializer(qs, many=True).data
        return Response(
            {"success": True, "count": len(data), "data": data},
            status=status.HTTP_200_OK,
        )

