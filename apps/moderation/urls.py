from django.urls import path
from .views import (
    ModerationReportListView,
    VerifyReportView,
    RejectReportView,
    ModerationStatsView
)

app_name = 'moderation'

urlpatterns = [
    path('reports/', ModerationReportListView.as_view(), name='report-list'),
    path('reports/<uuid:pk>/verify/', VerifyReportView.as_view(), name='report-verify'),
    path('reports/<uuid:pk>/reject/', RejectReportView.as_view(), name='report-reject'),
    path('stats/', ModerationStatsView.as_view(), name='stats'),
]
