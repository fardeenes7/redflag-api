from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import generics, status, views
from rest_framework.response import Response

from apps.accounts.services import record_report_outcome
from apps.moderation.permissions import IsModeratorOrAdmin
from apps.notifications.services import send_report_status_email
from apps.profiles.models import ReportedProfile
from apps.profiles.tasks import task_refresh_profile_stats
from apps.reports.models import Report
from apps.reports.serializers import ReportDetailSerializer


class ModerationReportListView(generics.ListAPIView):
    """
    GET /api/v1/moderation/reports/?status=pending
    """
    serializer_class = ReportDetailSerializer
    permission_classes = [IsModeratorOrAdmin]

    def get_queryset(self):
        qs = Report.objects.all().order_by('-created_at')
        status_param = self.request.query_params.get('status')
        if status_param:
            qs = qs.filter(status=status_param)
        return qs


class VerifyReportView(views.APIView):
    """
    POST /api/v1/moderation/reports/<id>/verify/
    """
    permission_classes = [IsModeratorOrAdmin]

    def post(self, request, pk, *args, **kwargs):
        try:
            report = Report.objects.get(pk=pk)
        except Report.DoesNotExist:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

        if report.status == 'verified':
            return Response({"detail": "Already verified."}, status=status.HTTP_400_BAD_REQUEST)

        report.status = 'verified'
        report.moderator = request.user
        report.reviewed_at = timezone.now()

        # Try to link or create profile
        if not report.reported_profile:
            profile, created = ReportedProfile.objects.get_or_create(
                platform=report.platform,
                platform_username=report.reported_username,
                defaults={'display_name': report.reported_username}
            )
            report.reported_profile = profile

        report.save()

        # Update reporter reputation
        record_report_outcome(report.reporter, 'verified')

        if report.reported_profile:
            task_refresh_profile_stats.delay(report.reported_profile.id)

        send_report_status_email(report, 'verified')

        serializer = ReportDetailSerializer(report)
        return Response(serializer.data)


class RejectReportView(views.APIView):
    """
    POST /api/v1/moderation/reports/<id>/reject/
    """
    permission_classes = [IsModeratorOrAdmin]

    def post(self, request, pk, *args, **kwargs):
        is_false_report = request.data.get('is_false_report', False)
        try:
            report = Report.objects.get(pk=pk)
        except Report.DoesNotExist:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

        if report.status == 'rejected':
            return Response({"detail": "Already rejected."}, status=status.HTTP_400_BAD_REQUEST)

        report.status = 'rejected'
        report.moderator = request.user
        report.reviewed_at = timezone.now()
        report.save()

        # Update reporter reputation
        record_report_outcome(report.reporter, 'rejected', is_false_report=is_false_report)

        if report.reported_profile:
            task_refresh_profile_stats.delay(report.reported_profile.id)

        send_report_status_email(report, 'rejected')

        serializer = ReportDetailSerializer(report)
        return Response(serializer.data)


class ModerationStatsView(views.APIView):
    """
    GET /api/v1/moderation/stats/
    """
    permission_classes = [IsModeratorOrAdmin]

    def get(self, request, *args, **kwargs):
        stats = Report.objects.aggregate(
            total=Count('id'),
            pending=Count('id', filter=Q(status='pending')),
            verified=Count('id', filter=Q(status='verified')),
            rejected=Count('id', filter=Q(status='rejected')),
            under_review=Count('id', filter=Q(status='under_review')),
        )
        return Response(stats)
