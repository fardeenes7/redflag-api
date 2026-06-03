from rest_framework import generics, permissions
from rest_framework.throttling import UserRateThrottle

from apps.profiles.models import MergeSuggestion, ProfileEnrichment, ReportedProfile
from apps.profiles.serializers import (
    MergeSuggestionCreateSerializer,
    MergeSuggestionListSerializer,
    ProfileEnrichmentCreateSerializer,
    ProfileEnrichmentListSerializer,
    PublicProfileSerializer,
    PublicReportSummarySerializer,
)
from apps.reports.models import Report


class PublicProfileDetailView(generics.RetrieveAPIView):
    """
    Retrieve a public profile by ID.
    Visible to everyone.
    """
    queryset = ReportedProfile.objects.filter(status='active')
    serializer_class = PublicProfileSerializer
    permission_classes = [permissions.AllowAny]
    lookup_field = 'id'

class PublicProfileReportsListView(generics.ListAPIView):
    """
    List verified reports for a specific profile.
    Visible to everyone.
    """
    serializer_class = PublicReportSummarySerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        profile_id = self.kwargs.get('id')
        return Report.objects.filter(
            reported_profile_id=profile_id,
            status='verified'
        ).order_by('-created_at')

class EnrichRateThrottle(UserRateThrottle):
    rate = '5/day'

class MergeRateThrottle(UserRateThrottle):
    rate = '3/day'

class ProfileEnrichView(generics.CreateAPIView):
    """
    Submit enrichment info for a profile.
    """
    serializer_class = ProfileEnrichmentCreateSerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [EnrichRateThrottle]

    def perform_create(self, serializer):
        profile_id = self.kwargs.get('id')
        serializer.save(
            submitted_by=self.request.user,
            status='pending',
            profile_id=profile_id
        )

class MyEnrichmentsListView(generics.ListAPIView):
    """
    List current user's enrichment submissions.
    """
    serializer_class = ProfileEnrichmentListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ProfileEnrichment.objects.filter(submitted_by=self.request.user)

class SuggestMergeView(generics.CreateAPIView):
    """
    Suggest that two profiles should be merged.
    """
    serializer_class = MergeSuggestionCreateSerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [MergeRateThrottle]

    def perform_create(self, serializer):
        serializer.save(
            suggested_by=self.request.user,
            status='pending'
        )

class MyMergeSuggestionsListView(generics.ListAPIView):
    """
    List current user's merge suggestions.
    """
    serializer_class = MergeSuggestionListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return MergeSuggestion.objects.filter(suggested_by=self.request.user)
