from rest_framework import serializers
from apps.profiles.models import ReportedProfile, ProfileLink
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
