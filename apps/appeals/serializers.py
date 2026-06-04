from rest_framework import serializers
from apps.appeals.models import Appeal


class AppealCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Appeal
        fields = [
            'profile',
            'appellant_email',
            'appellant_name',
            'reason',
            'supporting_evidence',
        ]

    def validate_profile(self, value):
        if value.status != 'active':
            raise serializers.ValidationError("Appeals can only be submitted for active profiles.")
        
        # Check for existing pending appeals
        if Appeal.objects.filter(profile=value, status__in=['submitted', 'under_review']).exists():
            raise serializers.ValidationError("A pending appeal already exists for this profile.")
        
        return value


class AppealDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Appeal
        fields = [
            'id',
            'profile',
            'appellant_email',
            'appellant_name',
            'reason',
            'supporting_evidence',
            'status',
            'resolution',
            'reviewed_at',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields


class AppealStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Appeal
        fields = [
            'id',
            'status',
            'created_at',
        ]
        read_only_fields = fields


class AppealReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Appeal
        fields = [
            'status',
            'reviewer_notes',
            'resolution',
        ]

    def validate_status(self, value):
        if value not in ['upheld', 'overturned', 'partially_overturned']:
            raise serializers.ValidationError("Invalid resolution status.")
        return value
