from django.utils import timezone
from .models import User
from apps.notifications.services import send_account_action_email

def recalculate_reputation(user: User) -> int:
    """
    Recalculates the reputation score for a user based on their report history.
    Score ranges from 0 to 100.
    """
    # Base score
    score = 50

    # +5 per verified report (max +30)
    verified_bonus = min(user.verified_reports_count * 5, 30)
    score += verified_bonus

    # -10 per rejected report (max -40)
    rejected_penalty = min(user.rejected_reports_count * 10, 40)
    score -= rejected_penalty

    # -25 per false report strike
    strike_penalty = user.false_report_strikes * 25
    score -= strike_penalty

    # +10 if account age > 30 days
    days_since_creation = (timezone.now() - user.created_at).days
    if days_since_creation > 30:
        score += 10

    # +5 if email verified (Currently all accounts are considered verified via NextAuth social login)
    # In a real scenario, we'd check a field like is_email_verified
    score += 5

    # Clamp to 0-100
    score = max(0, min(score, 100))

    # Update user fields
    user.reputation_score = score
    user.is_trusted_reporter = (score >= 80)
    user.save(update_fields=['reputation_score', 'is_trusted_reporter'])

    return score

def record_report_outcome(user: User, outcome: str, is_false_report: bool = False):
    """
    Records the outcome of a report and updates the user's reputation.
    Called when a moderator verifies or rejects a report.
    """
    old_strikes = user.false_report_strikes
    
    if outcome == 'verified':
        user.verified_reports_count += 1
    elif outcome == 'rejected':
        user.rejected_reports_count += 1
        if is_false_report:
            user.false_report_strikes += 1

    user.save(update_fields=[
        'verified_reports_count',
        'rejected_reports_count',
        'false_report_strikes'
    ])

    recalculate_reputation(user)

    if user.false_report_strikes > old_strikes:
        if user.false_report_strikes >= 3:
            user.is_active = False
            user.save(update_fields=['is_active'])
            send_account_action_email(user, 'suspended', reason="Exceeded maximum false report strikes.")
        else:
            send_account_action_email(user, 'warning', reason=f"You now have {user.false_report_strikes} strike(s) for submitting false reports.")

def get_triage_priority(report) -> str:
    """
    Determines the triage priority for a report based on the reporter's reputation.
    """
    reporter = report.reporter
    score = reporter.reputation_score

    if score >= 80:
        return 'high'
    elif score >= 30:
        return 'normal'
    else:
        return 'low'
