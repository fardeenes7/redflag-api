import logging
from uuid import UUID
from datetime import timezone
from django.utils import timezone as django_timezone
import os

from celery import shared_task
from django.conf import settings
from django.core.files.storage import default_storage

from apps.evidence.services import capture_screenshot
from apps.reports.models import ReportEvidence

logger = logging.getLogger(__name__)

@shared_task(queue='screenshots', bind=True, max_retries=2, default_retry_delay=30)
def task_capture_url_screenshot(self, url: str, report_evidence_id: str):
    try:
        evidence = ReportEvidence.objects.get(id=report_evidence_id)
    except ReportEvidence.DoesNotExist:
        logger.error(f"Evidence {report_evidence_id} not found.")
        return

    evidence.processing_status = 'processing'
    evidence.save(update_fields=['processing_status'])

    # Prepare local output path
    filename = f"screenshot_{report_evidence_id}.webp"
    # Using media root
    local_output_dir = os.path.join(settings.MEDIA_ROOT, 'evidence', 'screenshots')
    os.makedirs(local_output_dir, exist_ok=True)
    local_output_path = os.path.join(local_output_dir, filename)
    
    # Capture
    result = capture_screenshot(url, local_output_path)
    
    if not result or not os.path.exists(local_output_path):
        evidence.processing_status = 'failed'
        evidence.save(update_fields=['processing_status'])
        logger.error(f"Screenshot capture failed for {url}")
        raise self.retry()
        
    # Relative path for the db
    db_path = f"evidence/screenshots/{filename}"
    
    evidence.screenshot_path = db_path
    evidence.screenshot_captured_at = django_timezone.now()
    evidence.processing_status = 'done'
    evidence.save(update_fields=['screenshot_path', 'screenshot_captured_at', 'processing_status'])

    # Update SourceContent if applicable
    if evidence.report.source_content:
        # Avoid direct foreign key reference if possible, we should just update source content screenshot
        evidence.report.source_content.screenshot_path = db_path
        evidence.report.source_content.save(update_fields=['screenshot_path'])

    return result

@shared_task(queue='screenshots')
def task_capture_batch_screenshots(evidence_ids: list[str]):
    for evidence_id in evidence_ids:
        try:
            evidence = ReportEvidence.objects.get(id=evidence_id)
            if evidence.url:
                task_capture_url_screenshot.delay(evidence.url, str(evidence.id))
        except ReportEvidence.DoesNotExist:
            continue
