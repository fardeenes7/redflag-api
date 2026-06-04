from typing import Any
from apps.notifications.tasks import task_send_email

def send_report_status_email(report: Any, new_status: str) -> None:
    """Send email based on report status change."""
    if not report.reporter or not report.reporter.email:
        return
        
    context = {
        'user': {'name': report.reporter.display_name or report.reporter.email},
        'report': {'id': str(report.id)},
        'reason': getattr(report, 'moderator_notes', '') or ''
    }
    
    if new_status == 'pending':
        template = 'report_submitted'
        subject = 'Your report has been received'
    elif new_status == 'verified':
        template = 'report_verified'
        subject = 'Your report has been verified'
    elif new_status == 'rejected':
        template = 'report_rejected'
        subject = 'Your report was not verified'
    else:
        return
        
    task_send_email.delay(template, context, report.reporter.email, subject)

def send_appeal_email(appeal: Any, event: str) -> None:
    """Send email based on appeal event."""
    if not appeal.appellant_email:
        return
        
    context = {
        'user': {'name': appeal.appellant_name or appeal.appellant_email},
        'appeal': {
            'id': str(appeal.id),
            'status': getattr(appeal, 'status', ''),
            'get_status_display': getattr(appeal, 'get_status_display', lambda: appeal.status)(),
            'reviewer_notes': getattr(appeal, 'reviewer_notes', '') or ''
        }
    }
    
    if event == 'received':
        template = 'appeal_received'
        subject = 'We received your appeal'
    elif event == 'resolved':
        template = 'appeal_resolved'
        subject = 'Your appeal has been reviewed'
    else:
        return
        
    task_send_email.delay(template, context, appeal.appellant_email, subject)

def send_account_action_email(user: Any, action: str, reason: str = "") -> None:
    """Send email for account warnings or suspensions."""
    if not user.email:
        return
        
    context = {
        'user': {'name': user.display_name or user.email},
        'reason': reason
    }
    
    if action == 'warning':
        template = 'account_warning'
        subject = 'Your account has received a strike'
    elif action == 'suspended':
        template = 'account_suspended'
        subject = 'Your account has been suspended'
    else:
        return
        
    task_send_email.delay(template, context, user.email, subject)
