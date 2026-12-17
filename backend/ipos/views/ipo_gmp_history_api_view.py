from collections import OrderedDict
from datetime import timedelta
from typing import ClassVar

from django.conf import settings
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from ipos.models import GmpSnapshot, Ipo

MAX_DAYS = 90


@method_decorator(cache_page(settings.API_CACHE_SECONDS), name="get")
class IpoGmpHistoryApiView(APIView):
    """GET /api/v1/ipos/<slug>/gmp-history/?days=14 -> one series of points per source."""

    authentication_classes: ClassVar[list] = []
    permission_classes: ClassVar[list] = [AllowAny]

    def get(self, request, slug):
        ipo = get_object_or_404(Ipo, slug=slug)
        try:
            days = int(request.query_params.get("days", 14))
        except ValueError:
            return Response({"error": "days must be a number"}, status=status.HTTP_400_BAD_REQUEST)
        days = max(1, min(days, MAX_DAYS))

        snapshots = (
            GmpSnapshot.objects
            .filter(ipo=ipo, scraped_at__gte=timezone.now() - timedelta(days=days))
            .select_related("source")
            .order_by("source_id", "scraped_at")
        )
        series = OrderedDict()
        for snapshot in snapshots:
            entry = series.setdefault(snapshot.source_id, {
                "source": snapshot.source.code,
                "source_name": snapshot.source.name,
                "points": [],
            })
            entry["points"].append({"t": snapshot.scraped_at, "gmp": str(snapshot.gmp)})

        return Response({"ipo": ipo.slug, "days": days, "series": list(series.values())})
