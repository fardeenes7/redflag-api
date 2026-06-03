import pytest
from rest_framework.test import APIClient
from django.urls import reverse
from apps.accounts.models import User
from apps.reports.models import Report
from apps.profiles.models import ReportedProfile

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def moderator_user(db):
    return User.objects.create_user(email='mod@example.com', password='password', role='moderator')

@pytest.fixture
def normal_user(db):
    return User.objects.create_user(email='user@example.com', password='password', role='user')

@pytest.fixture
def pending_report(db, normal_user):
    return Report.objects.create(
        reporter=normal_user,
        platform='facebook',
        reported_username='badguy',
        status='pending'
    )

@pytest.mark.django_db
def test_moderation_queue_permissions(api_client, normal_user, moderator_user):
    url = reverse('moderation:report-list')
    
    # Unauthenticated
    response = api_client.get(url)
    assert response.status_code == 401

    # Normal user
    api_client.force_authenticate(user=normal_user)
    response = api_client.get(url)
    assert response.status_code == 403

    # Moderator
    api_client.force_authenticate(user=moderator_user)
    response = api_client.get(url)
    assert response.status_code == 200

@pytest.mark.django_db
def test_moderation_verify_report(api_client, moderator_user, pending_report):
    api_client.force_authenticate(user=moderator_user)
    url = reverse('moderation:report-verify', kwargs={'pk': pending_report.id})
    
    response = api_client.post(url)
    assert response.status_code == 200
    
    pending_report.refresh_from_db()
    assert pending_report.status == 'verified'
    assert pending_report.moderator == moderator_user
    assert pending_report.reported_profile is not None
    assert pending_report.reported_profile.platform_username == 'badguy'

@pytest.mark.django_db
def test_moderation_reject_report(api_client, moderator_user, pending_report):
    api_client.force_authenticate(user=moderator_user)
    url = reverse('moderation:report-reject', kwargs={'pk': pending_report.id})
    
    response = api_client.post(url)
    assert response.status_code == 200
    
    pending_report.refresh_from_db()
    assert pending_report.status == 'rejected'
    assert pending_report.moderator == moderator_user

@pytest.mark.django_db
def test_moderation_stats(api_client, moderator_user, normal_user):
    Report.objects.create(reporter=normal_user, platform='facebook', reported_username='u1', status='pending')
    Report.objects.create(reporter=normal_user, platform='facebook', reported_username='u2', status='verified')
    
    api_client.force_authenticate(user=moderator_user)
    url = reverse('moderation:stats')
    response = api_client.get(url)
    
    assert response.status_code == 200
    assert response.data['total'] == 2
    assert response.data['pending'] == 1
    assert response.data['verified'] == 1
