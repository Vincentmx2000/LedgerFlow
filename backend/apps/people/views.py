"""Views for People directory and Custom Role management."""
from django.db import transaction
from django.db.models import ProtectedError, Q
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.models import parse_uuid_or_none
from apps.common.pagination import build_list_response
from apps.transactions.models import Transaction
from apps.transactions.serializers import TransactionSerializer
from .models import DEFAULT_ROLES, Person, Role
from .serializers import (
    PersonSerializer,
    RoleSerializer,
    validate_person_payload,
    validate_role_name,
)


class PersonListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        role_filter = request.query_params.get("role") or request.query_params.get("type")
        group_filter = request.query_params.get("group")
        search = (request.query_params.get("search") or "").strip()

        qs = Person.objects.filter(user=request.user)

        if role_filter and role_filter != "All":
            qs = qs.filter(role=role_filter)

        if group_filter and group_filter != "All":
            qs = qs.filter(group=group_filter)

        if search:
            qs = qs.filter(
                Q(name__icontains=search)
                | Q(company_name__icontains=search)
                | Q(phone__icontains=search)
                | Q(email__icontains=search)
                | Q(group__icontains=search)
                | Q(role__icontains=search)
                | Q(address__icontains=search)
            )

        qs = qs.order_by("-created_at")
        return build_list_response(request, qs, PersonSerializer)

    def post(self, request):
        cleaned, errors = validate_person_payload(request.data, partial=False)
        if errors:
            return Response(
                {"success": False, "message": next(iter(errors.values())), "errors": errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        person = Person.objects.create(user=request.user, **cleaned)
        return Response(
            {
                "success": True,
                "message": f"{person.name} added successfully",
                "data": PersonSerializer(person).data,
            },
            status=status.HTTP_201_CREATED,
        )


class PersonDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_object(self, request, pk):
        uid = parse_uuid_or_none(pk)
        if not uid:
            return None
        return Person.objects.filter(id=uid, user=request.user).first()

    def get(self, request, pk):
        person = self._get_object(request, pk)
        if not person:
            return Response(
                {"success": False, "message": "Person not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(
            {"success": True, "data": PersonSerializer(person).data},
            status=status.HTTP_200_OK,
        )

    def _update(self, request, pk):
        person = self._get_object(request, pk)
        if not person:
            return Response(
                {"success": False, "message": "Person not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        cleaned, errors = validate_person_payload(request.data, partial=True)
        if errors:
            return Response(
                {"success": False, "message": next(iter(errors.values())), "errors": errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        for field, value in cleaned.items():
            setattr(person, field, value)
        person.save()

        return Response(
            {
                "success": True,
                "message": "Person updated successfully",
                "data": PersonSerializer(person).data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, pk):
        return self._update(request, pk)

    def patch(self, request, pk):
        return self._update(request, pk)

    def delete(self, request, pk):
        person = self._get_object(request, pk)
        if not person:
            return Response(
                {"success": False, "message": "Person not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        try:
            person.delete()
        except ProtectedError:
            return Response(
                {
                    "success": False,
                    "message": (
                        "Cannot delete this contact because they are part of one or more "
                        "split collections. Remove those split collections first."
                    ),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {"success": True, "message": "Person removed successfully"},
            status=status.HTTP_200_OK,
        )


class PersonTransactionsView(APIView):
    """Return all transactions associated with a specific contact owned by the user."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        uid = parse_uuid_or_none(pk)
        person = Person.objects.filter(id=uid, user=request.user).first() if uid else None
        if not person:
            return Response(
                {"success": False, "message": "Person not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        qs = (
            Transaction.objects.filter(user=request.user, party=person)
            .select_related("party")
            .order_by("-date", "-created_at")
        )
        return build_list_response(request, qs, TransactionSerializer)


class RoleListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        custom_roles = list(Role.objects.filter(user=request.user).order_by("created_at"))
        default_lower = {d.lower() for d in DEFAULT_ROLES}
        unique_custom_names = [
            r.name for r in custom_roles if r.name.lower() not in default_lower
        ]
        all_roles = [*DEFAULT_ROLES, *unique_custom_names]

        return Response(
            {
                "success": True,
                "count": len(all_roles),
                "data": all_roles,
                "roles": all_roles,
                "defaultRoles": DEFAULT_ROLES,
                "customRoles": unique_custom_names,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        raw_input = request.data.get("name") if "name" in request.data else request.data.get("role")
        name, error = validate_role_name(raw_input, request.user)
        if error:
            return Response(
                {"success": False, "message": error},
                status=status.HTTP_400_BAD_REQUEST,
            )

        role = Role.objects.create(user=request.user, name=name)
        return Response(
            {
                "success": True,
                "message": "Role created successfully",
                "data": RoleSerializer(role).data,
                "name": role.name,
            },
            status=status.HTTP_201_CREATED,
        )


class RoleDetailListView(APIView):
    """Returns full custom role objects with IDs for management UIs."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        custom_roles = Role.objects.filter(user=request.user).order_by("created_at")
        data = RoleSerializer(custom_roles, many=True).data
        return Response(
            {
                "success": True,
                "count": len(data),
                "defaultRoles": DEFAULT_ROLES,
                "data": data,
            },
            status=status.HTTP_200_OK,
        )


class RoleDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_object(self, request, pk):
        uid = parse_uuid_or_none(pk)
        if not uid:
            return None
        return Role.objects.filter(id=uid, user=request.user).first()

    def _update(self, request, pk):
        role = self._get_object(request, pk)
        if not role:
            return Response(
                {"success": False, "message": "Role not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        raw_input = request.data.get("name") if "name" in request.data else request.data.get("role")
        new_name, error = validate_role_name(raw_input, request.user, exclude_role_id=role.id)
        if error:
            return Response(
                {"success": False, "message": error},
                status=status.HTTP_400_BAD_REQUEST,
            )

        old_name = role.name
        with transaction.atomic():
            role.name = new_name
            role.save()
            # Keep existing contacts referencing this user's custom role in sync
            Person.objects.filter(user=request.user, role=old_name).update(role=new_name)

        return Response(
            {
                "success": True,
                "message": "Role updated successfully",
                "data": RoleSerializer(role).data,
                "name": role.name,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request, pk):
        return self._update(request, pk)

    def patch(self, request, pk):
        return self._update(request, pk)

    def delete(self, request, pk):
        role = self._get_object(request, pk)
        if not role:
            return Response(
                {"success": False, "message": "Role not found"},
                status=status.HTTP_404_NOT_FOUND,
            )
        role.delete()
        return Response(
            {"success": True, "message": "Role deleted successfully"},
            status=status.HTTP_200_OK,
        )

