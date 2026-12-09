import math

from rest_framework.response import Response


def _int(value, default, minimum=1, maximum=None):
    try:
        n = int(value)
    except (TypeError, ValueError):
        return default
    n = max(n, minimum)
    return min(n, maximum) if maximum else n


def paginate(request, queryset, serialize):
    """Page/limit pagination -> `{data, pagination}` response."""
    page = _int(request.query_params.get("page"), 1)
    limit = _int(request.query_params.get("limit"), 20, maximum=100)
    total = queryset.count()
    start = (page - 1) * limit
    items = list(queryset[start:start + limit])
    return Response({
        "data": [serialize(i) for i in items],
        "pagination": {"total": total, "page": page, "limit": limit, "pages": math.ceil(total / limit)},
    })
