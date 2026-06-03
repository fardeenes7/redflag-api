import hashlib
from urllib.parse import urlparse, urlunparse, parse_qs, urlencode
from typing import Tuple, Optional
from django.db import transaction
from apps.content.models import SourceContent

def normalize_url(url: str) -> str:
    """
    Strips tracking parameters (fbclid, utm_*, etc.),
    normalizes domain (e.g. www.facebook.com -> facebook.com),
    and strips trailing slashes to return a canonical URL.
    """
    if not url:
        return ""
    
    parsed = urlparse(url)
    
    # Normalize domain
    netloc = parsed.netloc.lower()
    if netloc.startswith('www.'):
        netloc = netloc[4:]
        
    # Strip tracking parameters
    qs = parse_qs(parsed.query)
    params_to_remove = {'fbclid', 'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content', 'ref'}
    clean_qs = {k: v for k, v in qs.items() if k not in params_to_remove}
    new_query = urlencode(clean_qs, doseq=True)
    
    # Strip trailing slash from path
    path = parsed.path
    if path.endswith('/') and len(path) > 1:
        path = path.rstrip('/')
        
    normalized = urlunparse((
        parsed.scheme.lower(),
        netloc,
        path,
        parsed.params,
        new_query,
        parsed.fragment
    ))
    
    return normalized

def get_or_create_source(url: str, platform: str, content_type: str) -> SourceContent:
    """
    Normalize URL, compute hash.
    Return existing SourceContent if hash matches.
    Create new record if not found.
    """
    normalized_url = normalize_url(url)
    url_hash = hashlib.sha256(normalized_url.encode('utf-8')).hexdigest()
    
    with transaction.atomic():
        source, created = SourceContent.objects.get_or_create(
            url_hash=url_hash,
            defaults={
                'url': normalized_url,
                'platform': platform,
                'content_type': content_type,
            }
        )
    return source

def refresh_content_stats(content_id: str):
    """
    Recount total reports and verified reports.
    Called after report verify/reject.
    """
    from apps.reports.models import Report
    source = SourceContent.objects.filter(id=content_id).first()
    if not source:
        return
        
    reports = Report.objects.filter(source_content=source)
    source.total_reports = reports.count()
    source.total_verified_reports = reports.filter(status='verified').count()
    source.save(update_fields=['total_reports', 'total_verified_reports'])
