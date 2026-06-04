import json
from celery import shared_task
from django.template.loader import render_to_string
from django.core.mail import EmailMultiAlternatives
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def task_send_email(self, template_prefix: str, context: dict, to_email: str, subject: str):
    """
    Generic email sending task.
    Context should be a dictionary of primitive types that can be serialized.
    """
    try:
        html_content = render_to_string(f"emails/{template_prefix}.html", context)
        text_content = render_to_string(f"emails/{template_prefix}.txt", context)
        
        msg = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@redflag.example.com'),
            to=[to_email]
        )
        msg.attach_alternative(html_content, "text/html")
        msg.send()
    except Exception as exc:
        logger.error(f"Error sending email to {to_email}: {exc}")
        raise self.retry(exc=exc)
