"""Views for PaymentPlan CRUD and completion toggling."""
from django.db.models import Q
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.models import parse_uuid_or_none
from .models import PaymentPlan, VALID_PLAN_STATUSES
from .serializers import PaymentPlanSerializer, validate_plan_payload


class PlanListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        status_filter = request.query_params.get("status")
        activity_type = request.query_params.get("activityType")
        search = (request.query_params.get("search") or "").strip()

        qs = PaymentPlan.objects.filter(user=request.user).select_related("party")

        if status_filter and status_filter != "All":
            qs = qs.filter(status=status_filter)

        if activity_type and activity_type != "All":
            qs = qs.filter(activity_type=activity_type)

        if search:
            qs = qs.filter(
                Q(notes__icontains=search)
                | Q(activity_type__icontains=search)
                | Q(party__name__icontains=search)
            )

        qs = qs.order_by("scheduled_date", "-created_at")
        data = PaymentPlanSerializer(qs, many=True).data
        return Response(
            {
                "success": True,
                "count": len(data),
                "data": data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        cleaned, errors = validate_plan_payload(request.data, request.user, partial=False)
        if errors:
            return Response(
                {"success": False, "message": next(iter(errors.values())), "errors": errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        plan = PaymentPlan.objects.create(user=request.user, **cleaned)
        plan = PaymentPlan.objects.select_related("party").get(pk=plan.pk)
        return Response(
            {
                "success": True,
                "message": f"{plan.activity_type} plan created successfully",
                "data": PaymentPlanSerializer(plan).data,
            },
            status=status.HTTP_201_CREATED,
        )


class PlanDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_object(self, request, pk):
        uid = parse_uuid_or_none(pk)
        if not uid:
            return None
        return PaymentPlan.objects.select_related("party").filter(id=uid, user=request.user).first()

    def get(self, request, pk):
        plan = self._get_object(request, pk)
        if not plan:
            return Response(
                {"success": False, "message": "Plan not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(
            {"success": True, "data": PaymentPlanSerializer(plan).data},
            status=status.HTTP_200_OK,
        )

    def _update(self, request, pk):
        plan = self._get_object(request, pk)
        if not plan:
            return Response(
                {"success": False, "message": "Plan not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        cleaned, errors = validate_plan_payload(request.data, request.user, partial=True)
        if errors:
            return Response(
                {"success": False, "message": next(iter(errors.values())), "errors": errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        for field, value in cleaned.items():
            setattr(plan, field, value)
        plan.save()
        plan = PaymentPlan.objects.select_related("party").get(pk=plan.pk)

        return Response(
            {
                "success": True,
                "message": "Plan updated successfully",
                "data": PaymentPlanSerializer(plan).data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, pk):
        return self._update(request, pk)

    def patch(self, request, pk):
        return self._update(request, pk)

    def delete(self, request, pk):
        plan = self._get_object(request, pk)
        if not plan:
            return Response(
                {"success": False, "message": "Plan not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        plan.delete()
        return Response(
            {"success": True, "message": "Plan deleted successfully"},
            status=status.HTTP_200_OK,
        )


class PlanCompleteView(APIView):
    permission_classes = [IsAuthenticated]

    def _set_status(self, request, pk):
        uid = parse_uuid_or_none(pk)
        plan = (
            PaymentPlan.objects.select_related("party").filter(id=uid, user=request.user).first()
            if uid
            else None
        )
        if not plan:
            return Response(
                {"success": False, "message": "Plan not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        target_status = request.data.get("status") or "Completed"
        if target_status not in VALID_PLAN_STATUSES:
            return Response(
                {
                    "success": False,
                    "message": f"Status must be one of: {', '.join(VALID_PLAN_STATUSES)}",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        plan.status = target_status
        plan.save(update_fields=["status", "updated_at"])
        return Response(
            {
                "success": True,
                "message": f"Plan marked as {target_status}",
                "data": PaymentPlanSerializer(plan).data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, pk):
        return self._set_status(request, pk)

    def patch(self, request, pk):
        return self._set_status(request, pk)

