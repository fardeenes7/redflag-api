from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import viewsets, permissions, status, decorators, response
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle
from apps.appeals.models import Appeal
from apps.appeals.serializers import (
    AppealCreateSerializer,
    AppealDetailSerializer,
    AppealStatusSerializer,
    AppealReviewSerializer
)
from apps.profiles.models import ReportedProfile
from apps.reports.models import Report
from apps.notifications.services import send_appeal_email


class AppealViewSet(viewsets.GenericViewSet):
    queryset = Appeal.objects.all()
    lookup_field = 'id'

    def get_permissions(self):
        if self.action in ['create', 'status_check']:
            return [permissions.AllowAny()]
        return [permissions.IsAdminUser()]

    def get_throttles(self):
        if self.action == 'create':
            return [AnonRateThrottle(), UserRateThrottle()]
        return super().get_throttles()

    def create(self, request):
        """
        POST /api/v1/appeals/ - Submit a new appeal
        """
        serializer = AppealCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        appeal = serializer.save(status='submitted')
        
        send_appeal_email(appeal, 'received')
        
        return response.Response(
            AppealStatusSerializer(appeal).data,
            status=status.HTTP_201_CREATED
        )

    @decorators.action(detail=True, methods=['get'], url_path='status')
    def status_check(self, request, id=None):
        """
        GET /api/v1/appeals/<id>/status/ - Check appeal status
        """
        appeal = self.get_object()
        serializer = AppealStatusSerializer(appeal)
        return response.Response(serializer.data)

    @decorators.action(detail=False, methods=['get'], url_path='moderation/queue', permission_classes=[permissions.IsAdminUser])
    def moderation_queue(self, request):
        """
        GET /api/v1/moderation/appeals/ - List appeals for moderation
        """
        status_filter = request.query_params.get('status', 'submitted')
        appeals = self.queryset.filter(status=status_filter)
        page = self.paginate_queryset(appeals)
        if page is not None:
            serializer = AppealDetailSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = AppealDetailSerializer(appeals, many=True)
        return response.Response(serializer.data)

    @decorators.action(detail=True, methods=['post'], url_path='review', permission_classes=[permissions.IsAdminUser])
    def review(self, request, id=None):
        """
        POST /api/v1/moderation/appeals/<id>/review/ - Review an appeal
        """
        appeal = self.get_object()
        
        # Enforce: reviewer must be different from original report moderators
        original_moderators = Report.objects.filter(
            reported_profile=appeal.profile,
            status='verified'
        ).values_list('moderator', flat=True).distinct()
        
        if request.user.id in original_moderators:
            return response.Response(
                {"detail": "You cannot review an appeal for a profile you moderated."},
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = AppealReviewSerializer(appeal, data=request.data)
        serializer.is_valid(raise_exception=True)
        
        new_status = serializer.validated_data['status']
        appeal.status = new_status
        appeal.reviewer = request.user
        appeal.reviewer_notes = serializer.validated_data.get('reviewer_notes', '')
        appeal.resolution = serializer.validated_data.get('resolution', '')
        appeal.reviewed_at = timezone.now()
        appeal.save()
        
        # Take action on profile based on status
        if new_status == 'overturned':
            profile = appeal.profile
            profile.status = 'removed'
            profile.threat_level = 0
            profile.save()
            # In a real scenario, we might also want to mark reports as rejected/overturned
            
        elif new_status == 'partially_overturned':
            # This would involve removing specific reports, which is more complex.
            # For now, we'll just log the resolution.
            pass
            
        send_appeal_email(appeal, 'resolved')
            
        return response.Response(AppealDetailSerializer(appeal).data)
