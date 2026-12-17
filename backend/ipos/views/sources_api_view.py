from typing import ClassVar

from django.db.models import OuterRef, Subquery
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from ingestion.models import ScrapeRun
from ipos.models import Source


class SourcesApiView(APIView):
    """GET /api/v1/sources/ - each source and how its last scrape went."""

    authentication_classes: ClassVar[list] = []
    permission_classes: ClassVar[list] = [AllowAny]

    def get(self, request):
        last_run = ScrapeRun.objects.filter(source=OuterRef("pk")).order_by("-started_at")
        sources = (
            Source.objects.filter(is_active=True)
            .annotate(  # correlated subqueries: the latest run per source, still one query
                last_run_status=Subquery(last_run.values("status")[:1]),
                last_run_at=Subquery(last_run.values("started_at")[:1]),
            )
            .order_by("name")
        )
        return Response([
            {
                "code": s.code,
                "name": s.name,
                "url": s.base_url or None,
                "last_success_at": s.last_success_at,
                "last_run_status": s.last_run_status,
                "last_run_at": s.last_run_at,
            }
            for s in sources
        ])
