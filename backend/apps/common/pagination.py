"""Optional page-number pagination preserving backward compatibility.

When neither `page` nor `page_size` query param is supplied, returns the full
list in the legacy `{ success, count, data }` format so existing React pages
continue working unchanged. When provided, returns paginated metadata alongside
`data`.
"""
from math import ceil
from rest_framework import status
from rest_framework.response import Response

DEFAULT_PAGE_SIZE = 25
MAX_PAGE_SIZE = 100


def build_list_response(request, queryset, serializer_class, extra=None):
    page_param = request.query_params.get("page")
    size_param = request.query_params.get("page_size") or request.query_params.get("pageSize")

    if page_param is None and size_param is None:
        data = serializer_class(queryset, many=True).data
        payload = {
            "success": True,
            "count": len(data),
            "data": data,
        }
        if extra:
            payload.update(extra)
        return Response(payload, status=status.HTTP_200_OK)

    try:
        page = int(page_param or 1)
    except (ValueError, TypeError):
        return Response(
            {"success": False, "message": "Invalid page number; must be a positive integer"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        page_size = int(size_param or DEFAULT_PAGE_SIZE)
    except (ValueError, TypeError):
        return Response(
            {"success": False, "message": "Invalid page_size; must be a positive integer"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if page < 1:
        return Response(
            {"success": False, "message": "Page number must be at least 1"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if page_size < 1 or page_size > MAX_PAGE_SIZE:
        return Response(
            {"success": False, "message": f"page_size must be between 1 and {MAX_PAGE_SIZE}"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    total = queryset.count()
    total_pages = max(1, ceil(total / page_size)) if total > 0 else 0
    offset = (page - 1) * page_size
    items = list(queryset[offset : offset + page_size])
    data = serializer_class(items, many=True).data

    payload = {
        "success": True,
        "count": total,
        "page": page,
        "pageSize": page_size,
        "totalPages": total_pages,
        "next": page + 1 if page < total_pages else None,
        "previous": page - 1 if page > 1 and total_pages > 0 else None,
        "data": data,
    }
    if extra:
        payload.update(extra)
    return Response(payload, status=status.HTTP_200_OK)
