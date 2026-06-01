from rest_framework import serializers

from .models import Report, ReportEvidence


class ReportEvidenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReportEvidence
        fields = ['id', 'evidence_type', 'file', 'url', 'raw_text']


class ReportCreateSerializer(serializers.ModelSerializer):
    evidence = ReportEvidenceSerializer(many=True, required=False)

    class Meta:
        model = Report
        fields = [
            'report_type', 'abuse_type', 'description', 'platform',
            'reported_username', 'evidence'
        ]

    def create(self, validated_data):
        evidence_data = validated_data.pop('evidence', [])
        # We assume the view will set reporter=request.user
        report = Report.objects.create(**validated_data)

        for evidence_item in evidence_data:
            ReportEvidence.objects.create(report=report, **evidence_item)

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
