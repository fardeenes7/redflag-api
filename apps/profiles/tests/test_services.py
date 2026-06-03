import pytest
from apps.profiles.models import ReportedProfile
from apps.reports.models import Report
from apps.accounts.models import User
from apps.profiles.services import calculate_threat_level, refresh_profile_stats

@pytest.fixture
def test_users(db):
    users = []
    for i in range(15):
        users.append(User.objects.create_user(email=f'user{i}@example.com', password='password'))
    return users

@pytest.fixture
def test_profile(db):
    return ReportedProfile.objects.create(
        platform='facebook',
        platform_username='bad_actor',
        display_name='Bad Actor'
    )

@pytest.mark.django_db
def test_calculate_threat_level_no_reports(test_profile):
    assert calculate_threat_level(test_profile) == 0

@pytest.mark.django_db
def test_calculate_threat_level_scales(test_users, test_profile):
    # 1 reporter
    Report.objects.create(reporter=test_users[0], reported_profile=test_profile, status='verified', platform='facebook')
    assert calculate_threat_level(test_profile) == 1
    
    # 2-3 reporters -> level 2
    Report.objects.create(reporter=test_users[1], reported_profile=test_profile, status='verified', platform='facebook')
    Report.objects.create(reporter=test_users[2], reported_profile=test_profile, status='verified', platform='facebook')
    assert calculate_threat_level(test_profile) == 2
    
    # 4-6 reporters -> level 3
    for i in range(3, 6):
        Report.objects.create(reporter=test_users[i], reported_profile=test_profile, status='verified', platform='facebook')
    assert calculate_threat_level(test_profile) == 3
    
    # 7-10 reporters -> level 4
    for i in range(6, 10):
        Report.objects.create(reporter=test_users[i], reported_profile=test_profile, status='verified', platform='facebook')
    assert calculate_threat_level(test_profile) == 4
    
    # >10 reporters -> level 5
    for i in range(10, 15):
        Report.objects.create(reporter=test_users[i], reported_profile=test_profile, status='verified', platform='facebook')
    assert calculate_threat_level(test_profile) == 5

@pytest.mark.django_db
def test_calculate_threat_level_ignores_unverified(test_users, test_profile):
    Report.objects.create(reporter=test_users[0], reported_profile=test_profile, status='pending', platform='facebook')
    Report.objects.create(reporter=test_users[1], reported_profile=test_profile, status='rejected', platform='facebook')
    assert calculate_threat_level(test_profile) == 0

@pytest.mark.django_db
def test_refresh_profile_stats(test_users, test_profile):
    Report.objects.create(reporter=test_users[0], reported_profile=test_profile, status='verified', platform='facebook')
    Report.objects.create(reporter=test_users[1], reported_profile=test_profile, status='verified', platform='facebook')
    Report.objects.create(reporter=test_users[2], reported_profile=test_profile, status='pending', platform='facebook')
    
    updated_profile = refresh_profile_stats(test_profile.id)
    assert updated_profile.verified_report_count == 2
    assert updated_profile.threat_level == 2
    assert updated_profile.status == 'active'
