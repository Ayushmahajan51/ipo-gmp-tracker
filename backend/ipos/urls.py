from django.urls import path

from ipos.views import HealthApiView, IpoGmpHistoryApiView, IposListApiView, SourcesApiView

urlpatterns = [
    path("api/v1/health/", HealthApiView.as_view(), name="health"),
    path("api/v1/ipos/", IposListApiView.as_view(), name="ipos-list"),
    path("api/v1/ipos/<slug:slug>/gmp-history/", IpoGmpHistoryApiView.as_view(), name="ipo-gmp-history"),
    path("api/v1/sources/", SourcesApiView.as_view(), name="sources-list"),
]
