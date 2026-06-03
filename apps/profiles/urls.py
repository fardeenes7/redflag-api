from django.urls import path

from apps.content.views import ProfileEvidenceView
from apps.profiles.views import (
    MyEnrichmentsListView,
    MyMergeSuggestionsListView,
    ProfileEnrichView,
    PublicProfileDetailView,
    PublicProfileReportsListView,
    SuggestMergeView,
)

app_name = "profiles"

urlpatterns = [
    path('<uuid:id>/', PublicProfileDetailView.as_view(), name='public-profile-detail'),
    path('<uuid:id>/reports/', PublicProfileReportsListView.as_view(), name='public-profile-reports'),
    path('<uuid:pk>/evidence/', ProfileEvidenceView.as_view(), name='public-profile-evidence'),
    path('<uuid:id>/enrich/', ProfileEnrichView.as_view(), name='profile-enrich'),
    path('enrichments/my/', MyEnrichmentsListView.as_view(), name='my-enrichments'),
    path('suggest-merge/', SuggestMergeView.as_view(), name='suggest-merge'),
    path('merge-suggestions/my/', MyMergeSuggestionsListView.as_view(), name='my-merge-suggestions'),
]
