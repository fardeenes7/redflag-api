import pytest
from unittest.mock import patch
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from django.core import mail
from apps.reports.models import Report
from apps.appeals.models import Appeal
from apps.profiles.models import ReportedProfile
from apps.notifications.tasks import task_send_email

User = get_user_model()

@pytest.fixture(autouse=True)
def override_caches(settings):
    settings.CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        }
    }
    settings.CELERY_TASK_ALWAYS_EAGER = True
    settings.CELERY_TASK_STORE_EAGER_RESULT = True

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def moderator(db):
    user = User.objects.create(email="mod@example.com", is_staff=True, role='moderator')
    return user

@pytest.fixture
def normal_user(db):
    user = User.objects.create(email="user@example.com")
    return user

@pytest.fixture
def pending_report(db, normal_user):
    return Report.objects.create(
        reporter=normal_user,
        platform='facebook',
        reported_username='testuser',
        status='pending'
    )

@pytest.fixture
def appeal(db):
    profile = ReportedProfile.objects.create(platform='facebook', platform_username='testuser')
    return Appeal.objects.create(
        profile=profile,
        appellant_email='appellant@example.com',
        appellant_name='Test Appellant',
        reason='Reason',
        status='submitted'
    )

@pytest.mark.django_db
@patch('apps.notifications.services.task_send_email.delay')
def test_email_sent_on_report_verification(mock_delay, api_client, moderator, pending_report):
    api_client.force_authenticate(user=moderator)
    response = api_client.post(f'/api/v1/moderation/reports/{pending_report.id}/verify/')
    assert response.status_code == 200
    mock_delay.assert_called_once()
    args, kwargs = mock_delay.call_args
    assert args[0] == 'report_verified'

@pytest.mark.django_db
@patch('apps.notifications.services.task_send_email.delay')
def test_email_sent_on_report_rejection(mock_delay, api_client, moderator, pending_report):
    api_client.force_authenticate(user=moderator)
    response = api_client.post(f'/api/v1/moderation/reports/{pending_report.id}/reject/')
    assert response.status_code == 200
    mock_delay.assert_called_once()
    args, kwargs = mock_delay.call_args
    assert args[0] == 'report_rejected'

@pytest.mark.django_db
@patch('apps.notifications.services.task_send_email.delay')
def test_appeal_confirmation_email_sent(mock_delay, api_client, db):
    profile = ReportedProfile.objects.create(platform='facebook', platform_username='testuser', status='active')
    response = api_client.post('/api/v1/appeals/', {
        'profile': profile.id,
        'appellant_email': 'appellant@example.com',
        'appellant_name': 'Test Appellant',
        'reason': 'Test Reason'
    })
    assert response.status_code == 201
    mock_delay.assert_called_once()
    args, kwargs = mock_delay.call_args
    assert args[0] == 'appeal_received'

@pytest.mark.django_db
@patch('apps.notifications.services.task_send_email.delay')
def test_appeal_resolution_email_sent(mock_delay, api_client, moderator, appeal):
    api_client.force_authenticate(user=moderator)
    appeal.status = 'submitted'
    appeal.save()
    response = api_client.post(f'/api/v1/appeals/{appeal.id}/review/', {
        'status': 'upheld',
        'reviewer_notes': 'Notes',
        'resolution': 'Resolution'
    })
    assert response.status_code == 200
    mock_delay.assert_called_once()
    args, kwargs = mock_delay.call_args
    assert args[0] == 'appeal_resolved'

@pytest.mark.django_db
@patch('apps.notifications.tasks.EmailMultiAlternatives.send')
def test_send_email_task_retry(mock_send):
    mock_send.side_effect = Exception("SMTP Error")
    context = {'user': {'name': 'Test User'}}
    with pytest.raises(Exception):
        task_send_email('report_submitted', context, 'test@example.com', 'Subject')
    assert mock_send.call_count == 1
