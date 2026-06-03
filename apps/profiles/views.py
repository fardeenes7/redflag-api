from rest_framework import generics, permissions
from apps.profiles.models import ReportedProfile
from apps.profiles.serializers import PublicProfileSerializer, PublicReportSummarySerializer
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
