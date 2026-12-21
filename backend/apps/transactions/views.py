"""Views for Transaction CRUD and filtering."""
from django.db.models import Q
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.models import parse_uuid_or_none
from apps.common.parsers import parse_iso_datetime
from .models import Transaction
from .serializers import TransactionSerializer, validate_transaction_payload


class TransactionListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        tx_type = request.query_params.get("type") or request.query_params.get("category")
        search = (request.query_params.get("search") or "").strip()
        party_id = request.query_params.get("party")
        uncategorized = request.query_params.get("uncategorized")
        start_date = request.query_params.get("startDate") or request.query_params.get("start_date")
        end_date = request.query_params.get("endDate") or request.query_params.get("end_date")

        qs = Transaction.objects.filter(user=request.user).select_related("party")

        if tx_type and tx_type != "All":
            qs = qs.filter(type=tx_type)

        if party_id:
            party_uid = parse_uuid_or_none(party_id)
            if party_uid:
                qs = qs.filter(party_id=party_uid)
            else:
                qs = qs.none()

        if uncategorized and uncategorized.lower() == "true":
            qs = qs.filter(party__isnull=True)

        if start_date:
            sd = parse_iso_datetime(start_date)
            if sd:
                qs = qs.filter(date__gte=sd)

        if end_date:
            ed = parse_iso_datetime(end_date)
            if ed:
                qs = qs.filter(date__lte=ed)

        if search:
            qs = qs.filter(
                Q(notes__icontains=search)
                | Q(type__icontains=search)
                | Q(party__name__icontains=search)
            )

        qs = qs.order_by("-date", "-created_at")
        data = TransactionSerializer(qs, many=True).data
        return Response(
            {
                "success": True,
                "count": len(data),
                "data": data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        cleaned, errors = validate_transaction_payload(request.data, request.user, partial=False)
        if errors:
            return Response(
                {"success": False, "message": next(iter(errors.values())), "errors": errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        tx = Transaction.objects.create(user=request.user, **cleaned)
        tx = Transaction.objects.select_related("party").get(pk=tx.pk)
        return Response(
            {
                "success": True,
                "message": f"{tx.type} transaction created successfully",
                "data": TransactionSerializer(tx).data,
            },
            status=status.HTTP_201_CREATED,
        )


class TransactionDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_object(self, request, pk):
        uid = parse_uuid_or_none(pk)
        if not uid:
            return None
        return Transaction.objects.select_related("party").filter(id=uid, user=request.user).first()

    def get(self, request, pk):
        tx = self._get_object(request, pk)
        if not tx:
            return Response(
                {"success": False, "message": "Transaction not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(
            {"success": True, "data": TransactionSerializer(tx).data},
            status=status.HTTP_200_OK,
        )

    def _update(self, request, pk):
        tx = self._get_object(request, pk)
        if not tx:
            return Response(
                {"success": False, "message": "Transaction not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        cleaned, errors = validate_transaction_payload(request.data, request.user, partial=True)
        if errors:
            return Response(
                {"success": False, "message": next(iter(errors.values())), "errors": errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        for field, value in cleaned.items():
            setattr(tx, field, value)
        tx.save()
        tx = Transaction.objects.select_related("party").get(pk=tx.pk)

        return Response(
            {
                "success": True,
                "message": "Transaction updated successfully",
                "data": TransactionSerializer(tx).data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, pk):
        return self._update(request, pk)

    def patch(self, request, pk):
        return self._update(request, pk)

    def delete(self, request, pk):
        tx = self._get_object(request, pk)
        if not tx:
            return Response(
                {"success": False, "message": "Transaction not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        tx.delete()
        return Response(
            {"success": True, "message": "Transaction deleted successfully"},
            status=status.HTTP_200_OK,
        )

