from django.conf import settings
from rest_framework import serializers

from apps.content.serializers import SourceContentSerializer

from .models import Report, ReportEvidence


class ReportEvidenceSerializer(serializers.ModelSerializer):
    embed_html = serializers.CharField(source='embed_cache.html_content', read_only=True)
    screenshot_url = serializers.SerializerMethodField()

    class Meta:
        model = ReportEvidence
        fields = ['id', 'evidence_type', 'file', 'url', 'raw_text', 'embed_html', 'screenshot_url', 'processing_status']

    def get_screenshot_url(self, obj):
        if obj.screenshot_path:
            return f"{settings.MEDIA_URL}{obj.screenshot_path}"
        return None


class ReportCreateSerializer(serializers.ModelSerializer):
    evidence = ReportEvidenceSerializer(many=True, required=False)
    source_url = serializers.URLField(required=False, allow_blank=True, write_only=True)
    content_type = serializers.CharField(required=False, allow_blank=True, write_only=True)

    class Meta:
        model = Report
        fields = [
            'report_type', 'abuse_type', 'description', 'platform',
            'reported_username', 'evidence', 'source_url', 'content_type'
        ]

    def create(self, validated_data):
        evidence_data = validated_data.pop('evidence', [])
        source_url = validated_data.pop('source_url', None)
        content_type = validated_data.pop('content_type', 'other')

        # We assume the view will set reporter=request.user
        report = Report.objects.create(**validated_data)

        for evidence_item in evidence_data:
            ReportEvidence.objects.create(report=report, **evidence_item)

        if not source_url:
            for item in evidence_data:
                if item.get('evidence_type') in ['url', 'link'] and item.get('url'):
                    source_url = item.get('url')
                    break

        if source_url:
            from apps.content.services import get_or_create_source
            platform = validated_data.get('platform', 'other')
            source_content = get_or_create_source(source_url, platform, content_type)
            report.source_content = source_content
            report.save(update_fields=['source_content'])

        return report


class ReportListSerializer(serializers.ModelSerializer):
    reporter_name = serializers.CharField(source='reporter.display_name', read_only=True)

    class Meta:
        model = Report
        fields = [
            'id', 'report_type', 'abuse_type', 'platform',
            'reported_username', 'status', 'created_at', 'reporter_name'
        ]




class ReportDetailSerializer(serializers.ModelSerializer):
    evidence = ReportEvidenceSerializer(many=True, read_only=True)
    reporter_name = serializers.CharField(source='reporter.display_name', read_only=True)
    moderator_name = serializers.CharField(source='moderator.display_name', read_only=True)
    source_content = SourceContentSerializer(read_only=True)

    class Meta:
        model = Report
        fields = [
            'id', 'reporter', 'reporter_name', 'reported_profile', 'source_content',
            'report_type', 'abuse_type', 'description', 'platform',
            'reported_username', 'status', 'moderator', 'moderator_name',
            'moderator_notes', 'reviewed_at', 'created_at', 'updated_at',
            'evidence'
        ]
        read_only_fields = ['status', 'moderator', 'moderator_notes', 'reviewed_at']
