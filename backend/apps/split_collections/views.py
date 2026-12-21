"""Views for Split & Collect with atomic creation and strict ownership."""
from django.db import transaction
from django.db.models import Prefetch, Q
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.models import parse_uuid_or_none
from .models import SplitCollection, SplitParticipant
from .serializers import SplitCollectionSerializer, validate_split_collection_payload


def _base_queryset(user):
    return SplitCollection.objects.filter(user=user).prefetch_related(
        Prefetch(
            "participants",
            queryset=SplitParticipant.objects.select_related("person").order_by("created_at"),
        )
    )


class SplitCollectionListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = _base_queryset(request.user).order_by("-date", "-created_at")
        data = SplitCollectionSerializer(qs, many=True).data
        return Response(
            {
                "success": True,
                "count": len(data),
                "data": data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        cleaned, error = validate_split_collection_payload(request.data, request.user)
        if error:
            return Response(
                {"success": False, "message": error},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            collection = SplitCollection.objects.create(
                user=request.user,
                title=cleaned["title"],
                total_amount=cleaned["total_amount"],
                date=cleaned["date"],
            )
            SplitParticipant.objects.bulk_create(
                [
                    SplitParticipant(
                        collection=collection,
                        person=p["person"],
                        share_amount=p["share_amount"],
                        status=p["status"],
                    )
                    for p in cleaned["participants"]
                ]
            )

        collection = _base_queryset(request.user).get(pk=collection.pk)
        return Response(
            {
                "success": True,
                "message": "Split collection created successfully",
                "data": SplitCollectionSerializer(collection).data,
            },
            status=status.HTTP_201_CREATED,
        )


class SplitCollectionDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_object(self, request, pk):
        uid = parse_uuid_or_none(pk)
        if not uid:
            return None
        return _base_queryset(request.user).filter(id=uid).first()

    def get(self, request, pk):
        collection = self._get_object(request, pk)
        if not collection:
            return Response(
                {"success": False, "message": "Split collection not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(
            {"success": True, "data": SplitCollectionSerializer(collection).data},
            status=status.HTTP_200_OK,
        )

    def delete(self, request, pk):
        uid = parse_uuid_or_none(pk)
        collection = SplitCollection.objects.filter(id=uid, user=request.user).first() if uid else None
        if not collection:
            return Response(
                {"success": False, "message": "Split collection not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        collection.delete()
        return Response(
            {"success": True, "message": "Split collection deleted successfully"},
            status=status.HTTP_200_OK,
        )


class SplitParticipantStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def _update_status(self, request, pk, participant_id):
        uid = parse_uuid_or_none(pk)
        part_uid = parse_uuid_or_none(participant_id)
        if not uid or not part_uid:
            return Response(
                {"success": False, "message": "Split collection or participant not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        requested_status = request.data.get("status")
        target_status = requested_status if requested_status in ("Paid", "Pending") else "Paid"

        with transaction.atomic():
            collection = SplitCollection.objects.filter(id=uid, user=request.user).first()
            if not collection:
                return Response(
                    {"success": False, "message": "Split collection not found"},
                    status=status.HTTP_404_NOT_FOUND,
                )

            # Match either participant ID or person ID (parity with Express controller)
            participant = (
                SplitParticipant.objects.select_for_update()
                .filter(collection=collection)
                .filter(Q(id=part_uid) | Q(person_id=part_uid))
                .first()
            )
            if not participant:
                return Response(
                    {"success": False, "message": "Participant not found in this split collection"},
                    status=status.HTTP_404_NOT_FOUND,
                )

            participant.status = target_status
            participant.save(update_fields=["status", "updated_at"])
            collection.save(update_fields=["updated_at"])

        collection = _base_queryset(request.user).get(pk=collection.pk)
        return Response(
            {
                "success": True,
                "message": f"Participant marked as {target_status}",
                "data": SplitCollectionSerializer(collection).data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, pk, participant_id):
        return self._update_status(request, pk, participant_id)

    def patch(self, request, pk, participant_id):
        return self._update_status(request, pk, participant_id)

