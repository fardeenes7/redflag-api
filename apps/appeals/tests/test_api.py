import pytest
from django.urls import reverse
from rest_framework import status
from apps.appeals.models import Appeal
from apps.profiles.models import ReportedProfile
from apps.accounts.models import User

@pytest.mark.django_db
class TestAppealAPI:
    def test_create_appeal(self, client):
        profile = ReportedProfile.objects.create(
            display_name="Target User",
            platform="facebook",
            platform_username="target.user",
            status="active"
        )
        
        url = reverse('appeal-list')
        data = {
            'profile': str(profile.id),
            'appellant_email': 'test@example.com',
            'appellant_name': 'Test User',
            'reason': 'This is a test appeal reason.'
        }
        
        response = client.post(url, data)
        assert response.status_code == status.HTTP_201_CREATED
        assert Appeal.objects.count() == 1
        assert Appeal.objects.first().status == 'submitted'

    def test_check_appeal_status(self, client):
        profile = ReportedProfile.objects.create(
            display_name="Target User",
            platform="facebook",
            platform_username="target.user",
            status="active"
        )
        appeal = Appeal.objects.create(
            profile=profile,
            appellant_email='test@example.com',
            appellant_name='Test User',
            reason='Test reason'
        )
        
        url = reverse('appeal-status-check', kwargs={'id': str(appeal.id)})
        response = client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['status'] == 'submitted'

    def test_appeal_moderation_queue_requires_admin(self, client):
        url = reverse('appeal-moderation-queue')
        response = client.get(url)
        # DRF returns 403 Forbidden for unauthenticated users when DEFAULT_PERMISSION_CLASSES is IsAuthenticatedOrReadOnly
        # but here the view requires IsAdminUser which often results in 403 if not authenticated
        assert response.status_code == status.HTTP_403_FORBIDDEN
