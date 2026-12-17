import logging
from typing import ClassVar

from django.conf import settings
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from config.pagination import CustomPagination
from ipos.models import Ipo
from ipos.transformers import IpoTransformer
from utils.dynamic_filter import SortField, apply_ordering

logger = logging.getLogger("ipos")

IPO_SORTABLE_FIELDS = [
    SortField("open_date", "Open date"),
    SortField("close_date", "Close date"),
    SortField("listing_date", "Listing date"),
    SortField("name", "Name"),
    SortField("consensus_gmp", "GMP", "summary__consensus_gmp"),
    SortField("est_gain_pct", "Est. gain %", "summary__est_gain_pct"),
]


@method_decorator(cache_page(settings.API_CACHE_SECONDS), name="get")
class IposListApiView(APIView):
    """
    GET /api/v1/ipos/

    Query Parameters:
    - single: 'true' -> one IPO by slug, with the latest GMP from each source
    - slug: IPO slug (single lookup)
    - status: upcoming | open | closed | listed (comma -> several)
    - board: mainboard | sme
    - search: case-insensitive contains on name
    - order_by / sort_order: see IPO_SORTABLE_FIELDS, asc | desc
    - l / o: limit (default 50, max 200) / offset
    """

    authentication_classes: ClassVar[list] = []
    permission_classes: ClassVar[list] = [AllowAny]
    pagination_class = CustomPagination

    @staticmethod
    def get_base_queryset():
        return Ipo.objects.select_related("summary")  # JOIN the summary: one query for the whole page

    def get(self, request):
        try:
            if request.query_params.get("single", "").lower() == "true":
                slug = request.query_params.get("slug")
                if not slug:
                    return Response({"error": "slug is required for single record retrieval"},
                                    status=status.HTTP_400_BAD_REQUEST)
                ipo = get_object_or_404(self.get_base_queryset(), slug=slug)
                transformer = IpoTransformer().set_default_includes(["summary", "sources"])
                return Response(transformer.get_item(ipo), status=status.HTTP_200_OK)

            filters = Q()

            statuses = [s.strip() for s in request.query_params.get("status", "").split(",") if s.strip()]
            if statuses:
                invalid = set(statuses) - set(Ipo.Status.values)
                if invalid:
                    raise ValueError(f"unknown status: {', '.join(sorted(invalid))}")
                filters &= Q(status__in=statuses)

            board = request.query_params.get("board")
            if board:
                if board not in Ipo.Board.values:
                    raise ValueError(f"unknown board: {board}")
                filters &= Q(board=board)

            search = request.query_params.get("search", "").strip()
            if search:
                filters &= Q(name__icontains=search)

            queryset = apply_ordering(
                self.get_base_queryset().filter(filters),
                request,
                IPO_SORTABLE_FIELDS,
                ("-open_date", "id"),
            )
            paginator = self.pagination_class()
            page = paginator.paginate_queryset(queryset, request, view=self)
            transformer = IpoTransformer().set_default_includes(["summary"])
            return paginator.get_paginated_response(transformer.get_items(page))

        except Http404:
            raise
        except ValueError as e:
            return Response({"error": "Invalid parameter value", "details": str(e)},
                            status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error retrieving IPOs: {e!r}")
            return Response({"error": "Failed to retrieve IPOs"},
                            status=status.HTTP_500_INTERNAL_SERVER_ERROR)
