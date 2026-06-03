from django.urls import path
from apps.profiles.views import PublicProfileDetailView, PublicProfileReportsListView
from apps.content.views import ProfileEvidenceView

app_name = "profiles"

urlpatterns = [
    path('<uuid:id>/', PublicProfileDetailView.as_view(), name='public-profile-detail'),
    path('<uuid:id>/reports/', PublicProfileReportsListView.as_view(), name='public-profile-reports'),
    path('<uuid:pk>/evidence/', ProfileEvidenceView.as_view(), name='public-profile-evidence'),
]
