from django.urls import path
from .views import (
    SourceContentDetailView,
    SourceContentReportsView,
    SourceContentLookupView,
    ProfileEvidenceView
)

urlpatterns = [
    path('lookup/', SourceContentLookupView.as_view(), name='content-lookup'),
    path('<uuid:pk>/', SourceContentDetailView.as_view(), name='content-detail'),
    path('<uuid:pk>/reports/', SourceContentReportsView.as_view(), name='content-reports'),
]
