from rest_framework import serializers

from apps.content.models import SourceContent
from apps.reports.models import Report


class SourceContentSerializer(serializers.ModelSerializer):
    class Meta:
        model = SourceContent
        fields = [
            'id', 'url', 'platform', 'content_type', 'title',
            'author_username', 'total_reports', 'total_verified_reports', 'created_at'
        ]

class SourceContentDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = SourceContent
        fields = [
            'id', 'url', 'platform', 'content_type', 'title',
            'author_username', 'total_reports', 'total_verified_reports', 'created_at',
            'embed_html', 'screenshot_path', 'raw_text'
        ]

class ContentReportEvidenceSerializer(serializers.Serializer):
    evidence_type = serializers.CharField(read_only=True)
    file = serializers.FileField(read_only=True)
    url = serializers.URLField(read_only=True)
    raw_text = serializers.CharField(read_only=True)

class ContentReportSerializer(serializers.ModelSerializer):
    evidence = ContentReportEvidenceSerializer(many=True, read_only=True)

    class Meta:
        model = Report
        fields = [
            'id', 'abuse_type', 'reported_username', 'status', 'created_at', 'evidence'
        ]
