from rest_framework import pagination


class CustomPagination(pagination.LimitOffsetPagination):
    """?l=<limit>&o=<offset>, same shape as dslr/pagination.py."""

    default_limit = 50
    limit_query_param = "l"
    offset_query_param = "o"
    max_limit = 200
