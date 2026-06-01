"""
apps/search/serializers.py

Search result serializer for ReportedProfile.
Module 1.3 — Search System.
"""
from rest_framework import serializers

from apps.profiles.models import ReportedProfile


class SearchResultSerializer(serializers.ModelSerializer):
    profile_photo_url = serializers.SerializerMethodField()

    class Meta:
        model = ReportedProfile
        fields = [
            'id',
            'platform',
            'platform_username',
            'display_name',
            'profile_photo_url',
            'threat_level',
            'verified_report_count',
            'status',
        ]
        read_only_fields = fields

    def get_profile_photo_url(self, obj):
        if not obj.profile_photo:
            return None
        request = self.context.get('request')
        if request:
            return request.build_absolute_uri(obj.profile_photo.url)
        return obj.profile_photo.url
