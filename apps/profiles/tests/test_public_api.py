import pytest
from django.urls import reverse
from rest_framework import status
from apps.profiles.models import ReportedProfile
from apps.reports.models import Report
from django.contrib.auth import get_user_model

User = get_user_model()

@pytest.fixture
def api_client():
    from rest_framework.test import APIClient
    return APIClient()

@pytest.fixture
def reporter(db):
    return User.objects.create_user(username="reporter", email="reporter@example.com", password="password123")

@pytest.fixture
def active_profile(db):
    return ReportedProfile.objects.create(
        platform="facebook",
        platform_username="testuser",
        display_name="Test User",
        status="active",
        threat_level=2,
        verified_report_count=1
    )

@pytest.fixture
def pending_profile(db):
    return ReportedProfile.objects.create(
        platform="twitter",
        platform_username="pendinguser",
        display_name="Pending User",
        status="pending"
    )

@pytest.mark.django_db
class TestPublicProfileAPI:
    def test_get_active_profile_detail(self, api_client, active_profile):
        url = reverse('profiles:public-profile-detail', kwargs={'id': active_profile.id})
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['display_name'] == "Test User"
        assert response.data['platform_username'] == "testuser"
        assert 'threat_level' in response.data
        assert 'verified_report_count' in response.data

    def test_get_pending_profile_detail_returns_404(self, api_client, pending_profile):
        url = reverse('profiles:public-profile-detail', kwargs={'id': pending_profile.id})
        response = api_client.get(url)
        
        # Public API should only show active profiles
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_get_profile_reports_only_verified(self, api_client, active_profile, reporter):
        # Create a verified report
        Report.objects.create(
            reporter=reporter,
            reported_profile=active_profile,
            abuse_type="harassment",
            platform="facebook",
            reported_username="testuser",
            status="verified"
        )
        # Create a pending report
        Report.objects.create(
            reporter=reporter,
            reported_profile=active_profile,
            abuse_type="threat",
            platform="facebook",
            reported_username="testuser",
            status="pending"
        )
        
        url = reverse('profiles:public-profile-reports', kwargs={'id': active_profile.id})
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1
        assert response.data[0]['abuse_type'] == "harassment"
        # Check that reporter identity is NOT in the response
        assert 'reporter' not in response.data[0]
        assert 'reporter_id' not in response.data[0]

    def test_public_reports_list_no_reporter_pii(self, api_client, active_profile, reporter):
        Report.objects.create(
            reporter=reporter,
            reported_profile=active_profile,
            abuse_type="harassment",
            platform="facebook",
            reported_username="testuser",
            status="verified"
        )
        
        url = reverse('profiles:public-profile-reports', kwargs={'id': active_profile.id})
        response = api_client.get(url)
        
        # Verify response keys
        allowed_keys = {'id', 'abuse_type', 'platform', 'created_at'}
        for report in response.data:
            assert set(report.keys()) == allowed_keys
