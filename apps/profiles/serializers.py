from rest_framework import serializers

from apps.profiles.models import MergeSuggestion, ProfileEnrichment, ProfileLink, ReportedProfile
from apps.reports.models import Report


class ProfileLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProfileLink
        fields = ['id', 'platform', 'platform_username', 'url']

class PublicProfileSerializer(serializers.ModelSerializer):
    links = ProfileLinkSerializer(many=True, read_only=True)

    class Meta:
        model = ReportedProfile
        fields = [
            'id',
            'platform',
            'platform_username',
            'display_name',
            'profile_photo',
            'threat_level',
            'verified_report_count',
            'status',
            'links',
            'created_at'
        ]
        read_only_fields = fields

class PublicReportSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Report
        fields = [
            'id',
            'abuse_type',
            'platform',
            'created_at'
        ]
        read_only_fields = fields



class ProfileEnrichmentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProfileEnrichment
        fields = ['field_name', 'platform', 'value_text', 'value_file', 'reason']

    def validate_reason(self, value):
        if len(value) < 10:
            raise serializers.ValidationError("Reason must be at least 10 characters long.")
        return value

class ProfileEnrichmentListSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProfileEnrichment
        fields = ['id', 'field_name', 'platform', 'value_text', 'status', 'created_at']
        read_only_fields = fields

class ProfileSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = ReportedProfile
        fields = ['id', 'platform', 'platform_username', 'display_name', 'profile_photo']

class MergeSuggestionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = MergeSuggestion
        fields = ['profile_a', 'profile_b', 'reason', 'supporting_evidence']

    def validate(self, data):
        profile_a = data.get('profile_a')
        profile_b = data.get('profile_b')
        if profile_a == profile_b:
            raise serializers.ValidationError("Profiles must be different.")
        if profile_a.status != 'active' or profile_b.status != 'active':
            raise serializers.ValidationError("Both profiles must be active.")
        return data
class MergeSuggestionListSerializer(serializers.ModelSerializer):
    profile_a = ProfileSummarySerializer(read_only=True)
    profile_b = ProfileSummarySerializer(read_only=True)

    class Meta:
        model = MergeSuggestion
        fields = ['id', 'profile_a', 'profile_b', 'status', 'created_at']
        read_only_fields = fields
