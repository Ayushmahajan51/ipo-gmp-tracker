from typing import ClassVar

from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthApiView(APIView):
    """GET /api/v1/health/ - for Render's health check. Doesn't touch the database,
    so health checks never wake Neon up."""

    authentication_classes: ClassVar[list] = []
    permission_classes: ClassVar[list] = [AllowAny]
    throttle_classes: ClassVar[list] = []

    def get(self, request):
        return Response({"status": "ok"})
