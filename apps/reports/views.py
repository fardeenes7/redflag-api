from rest_framework import generics, permissions
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser

from .models import Report
from .serializers import ReportCreateSerializer, ReportDetailSerializer, ReportListSerializer
from apps.embeds.tasks import task_fetch_oembed
from apps.evidence.tasks import task_capture_url_screenshot
from apps.notifications.services import send_report_status_email


class ReportCreateView(generics.CreateAPIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    serializer_class = ReportCreateSerializer

    def perform_create(self, serializer):
        report = serializer.save(reporter=self.request.user)
        
        # Dispatch tasks for url evidence
        for evidence in report.evidence.all():
            if evidence.evidence_type in ['url', 'link'] and evidence.url:
                evidence.processing_status = 'processing'
                evidence.save(update_fields=['processing_status'])
                task_fetch_oembed.delay(evidence.url, str(evidence.id))
                task_capture_url_screenshot.delay(evidence.url, str(evidence.id))

        send_report_status_email(report, 'pending')


class MyReportsView(generics.ListAPIView):
    serializer_class = ReportListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Report.objects.filter(reporter=self.request.user)


class ReportDetailView(generics.RetrieveAPIView):
    serializer_class = ReportDetailSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Report.objects.filter(reporter=self.request.user)
