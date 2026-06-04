import logging
from celery.signals import task_success
from django.db import transaction

logger = logging.getLogger(__name__)

@task_success.connect
def handle_evidence_processing_success(sender=None, result=None, **kwargs):
    if sender and sender.name in ['apps.evidence.tasks.task_capture_url_screenshot', 'apps.embeds.tasks.task_fetch_oembed']:
        try:
            # We need the evidence ID to get the source content. 
            # The task needs to either return it or we fetch it from args.
            from apps.reports.models import ReportEvidence
            from apps.content.services import sync_source_content_media
            
            args = kwargs.get('args', [])
            if len(args) >= 2:
                # Both tasks take (url, report_evidence_id)
                evidence_id = args[1]
                evidence = ReportEvidence.objects.get(id=evidence_id)
                if evidence.report and evidence.report.source_content:
                    sync_source_content_media(evidence.report.source_content)
        except Exception as e:
            logger.error(f"Error in handle_evidence_processing_success: {e}")
