from dataclasses import dataclass


@dataclass
class SortField:
    name: str          # what the client sends: ?order_by=<name>
    label: str         # human label for the frontend
    field: str = ""    # ORM path to sort on; defaults to name (e.g. "summary__est_gain_pct")


def apply_ordering(queryset, request, sortable, default_ordering):
    """Order from ?order_by=<name>&sort_order=asc|desc, whitelisted by `sortable`.

    Never pass a raw query param to order_by(): the whitelist stops clients sorting on
    (and so probing) columns they shouldn't see. Nulls always go last.
    """
    from django.db.models import F

    by_name = {field.name: field for field in sortable}
    requested = by_name.get(request.query_params.get("order_by", ""))
    if not requested:
        return queryset.order_by(*default_ordering)
    path = requested.field or requested.name
    descending = request.query_params.get("sort_order", "asc").lower() == "desc"
    expression = F(path).desc(nulls_last=True) if descending else F(path).asc(nulls_last=True)
    return queryset.order_by(expression, "id")
