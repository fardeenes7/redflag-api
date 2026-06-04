import pytest
from django.utils import timezone
from datetime import timedelta
from apps.accounts.models import User
from apps.accounts.services import recalculate_reputation, record_report_outcome, get_triage_priority
from apps.reports.models import Report

@pytest.mark.django_db
class TestReputationSystem:
    def test_base_reputation(self):
        user = User.objects.create_user(email="test@example.com")
        recalculate_reputation(user)
        # 50 (base) + 5 (verified via social) = 55
        assert user.reputation_score == 55
        assert user.is_trusted_reporter is False

    def test_reputation_verified_bonus(self):
        user = User.objects.create_user(email="bonus@example.com")
        user.verified_reports_count = 2
        recalculate_reputation(user)
        # 50 + 5 (verified) + 10 (2*5) = 65
        assert user.reputation_score == 65

    def test_reputation_verified_bonus_cap(self):
        user = User.objects.create_user(email="cap@example.com")
        user.verified_reports_count = 10
        recalculate_reputation(user)
        # 50 + 5 + 30 (cap) = 85
        assert user.reputation_score == 85
        assert user.is_trusted_reporter is True

    def test_reputation_rejected_penalty(self):
        user = User.objects.create_user(email="penalty@example.com")
        user.rejected_reports_count = 2
        recalculate_reputation(user)
        # 55 - 20 = 35
        assert user.reputation_score == 35

    def test_reputation_strike_penalty(self):
        user = User.objects.create_user(email="strike@example.com")
        user.false_report_strikes = 1
        recalculate_reputation(user)
        # 55 - 25 = 30
        assert user.reputation_score == 30

    def test_account_age_bonus(self):
        user = User.objects.create_user(email="old@example.com")
        user.created_at = timezone.now() - timedelta(days=31)
        user.save()
        recalculate_reputation(user)
        # 55 + 10 = 65
        assert user.reputation_score == 65

    def test_record_report_outcome_verified(self):
        user = User.objects.create_user(email="record_v@example.com")
        record_report_outcome(user, 'verified')
        assert user.verified_reports_count == 1
        assert user.reputation_score == 60 # 55 + 5

    def test_record_report_outcome_rejected_false(self):
        user = User.objects.create_user(email="record_f@example.com")
        record_report_outcome(user, 'rejected', is_false_report=True)
        assert user.rejected_reports_count == 1
        assert user.false_report_strikes == 1
        # 55 - 10 (rejected) - 25 (strike) = 20
        assert user.reputation_score == 20

    def test_account_deactivation_on_strikes(self):
        user = User.objects.create_user(email="deactivate@example.com")
        record_report_outcome(user, 'rejected', is_false_report=True)
        record_report_outcome(user, 'rejected', is_false_report=True)
        assert user.is_active is True
        record_report_outcome(user, 'rejected', is_false_report=True)
        assert user.is_active is False
        assert user.false_report_strikes == 3

    def test_triage_priority(self):
        user = User.objects.create_user(email="priority@example.com")
        report = Report(reporter=user, platform="FB", reported_username="badguy")
        
        # Default (55)
        assert get_triage_priority(report) == 'normal'
        
        # Trusted (80+)
        user.verified_reports_count = 10
        recalculate_reputation(user)
        assert get_triage_priority(report) == 'high'
        
        # Low Cred (<30)
        user.false_report_strikes = 3
        recalculate_reputation(user)
        assert get_triage_priority(report) == 'low'
