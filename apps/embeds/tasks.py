from celery import shared_task
from django.utils import timezone
from datetime import timedelta
import logging

from apps.embeds.services import get_or_fetch_embed, OEmbedFetchError
from apps.embeds.models import EmbedCache
from apps.reports.models import ReportEvidence
from apps.content.models import SourceContent

logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def task_fetch_oembed(self, url: str, report_evidence_id: str):
    try:
        embed = get_or_fetch_embed(url)
        
        evidence = ReportEvidence.objects.get(id=report_evidence_id)
        evidence.embed_cache = embed
        evidence.save(update_fields=['embed_cache'])
        
        report = evidence.report
        
        if report.source_content:
            report.source_content.embed_html = embed.oembed_html
            report.source_content.save()
            
    except OEmbedFetchError as e:
        logger.error(f"Failed to fetch oEmbed for {url}: {e}")
        # Optionally, handle failure on evidence if a field existed
        # e.g., evidence.embed_status = 'failed'; evidence.save()
        raise self.retry(exc=e)
    except Exception as e:
        logger.error(f"Error processing oEmbed for {url}: {e}")

@shared_task
def task_refresh_expired_embeds():
    now = timezone.now()
    threshold = now - timedelta(days=30)
    expired_embeds = EmbedCache.objects.filter(fetched_at__lte=threshold)
    
    for embed in expired_embeds:
        try:
            new_embed = get_or_fetch_embed(embed.original_url)
            # Update linked SourceContent records
            SourceContent.objects.filter(url=embed.original_url).update(
                embed_html=new_embed.oembed_html
            )
        except Exception as e:
            logger.error(f"Failed to refresh embed {embed.original_url}: {e}")
            embed.is_valid = False
            embed.save()
