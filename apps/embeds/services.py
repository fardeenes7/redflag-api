import re
import requests
from urllib.parse import quote_plus
from datetime import timedelta
from django.utils import timezone
from django.conf import settings
from rest_framework.exceptions import ValidationError
from .models import EmbedCache

class OEmbedFetchError(Exception):
    pass

def validate_social_url(url: str) -> tuple[bool, str]:
    if not url:
        return False, ""
    
    facebook_pattern = re.compile(r'^https?://(www\.)?facebook\.com/.*')
    instagram_pattern = re.compile(r'^https?://(www\.)?instagram\.com/.*')
    twitter_pattern = re.compile(r'^https?://(www\.)?(twitter\.com|x\.com)/.*')

    if facebook_pattern.match(url):
        return True, "facebook"
    if instagram_pattern.match(url):
        return True, "instagram"
    if twitter_pattern.match(url):
        return True, "twitter"
    
    return False, ""

def fetch_oembed(url: str) -> dict:
    is_valid, platform = validate_social_url(url)
    if not is_valid:
        raise OEmbedFetchError("Invalid or unsupported URL")

    encoded_url = quote_plus(url)
    endpoint = None

    if platform == 'facebook':
        endpoint = f"https://www.facebook.com/plugins/post/oembed.json?url={encoded_url}"
        if getattr(settings, 'FACEBOOK_ACCESS_TOKEN', None):
            endpoint += f"&access_token={settings.FACEBOOK_ACCESS_TOKEN}"
    elif platform == 'instagram':
        token = getattr(settings, 'FACEBOOK_ACCESS_TOKEN', '')
        if not token:
            raise OEmbedFetchError("Instagram oEmbed requires an access token")
        endpoint = f"https://graph.facebook.com/v18.0/instagram_oembed?url={encoded_url}&access_token={token}"
    elif platform == 'twitter':
        endpoint = f"https://publish.twitter.com/oembed?url={encoded_url}"

    try:
        response = requests.get(endpoint, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        return {
            "html": data.get("html", ""),
            "author_name": data.get("author_name", ""),
            "thumbnail_url": data.get("thumbnail_url", ""),
            "json": data,
        }
    except requests.exceptions.RequestException as e:
        raise OEmbedFetchError(f"Failed to fetch oEmbed data: {e}")

def get_or_fetch_embed(url: str) -> EmbedCache:
    is_valid, platform = validate_social_url(url)
    if not is_valid:
        raise ValidationError("Invalid or unsupported URL")

    now = timezone.now()
    cache_qs = EmbedCache.objects.filter(original_url=url)
    if cache_qs.exists():
        embed = cache_qs.first()
        if embed.is_valid and (not embed.expires_at or embed.expires_at > now):
            return embed

    try:
        data = fetch_oembed(url)
        embed, created = EmbedCache.objects.update_or_create(
            original_url=url,
            defaults={
                'platform': platform,
                'oembed_html': data['html'],
                'oembed_json': data['json'],
                'thumbnail_url': data.get('thumbnail_url'),
                'author_name': data.get('author_name'),
                'is_valid': True,
                'fetched_at': now,
                'expires_at': now + timedelta(days=30),
            }
        )
        return embed
    except OEmbedFetchError as e:
        embed, created = EmbedCache.objects.update_or_create(
            original_url=url,
            defaults={
                'platform': platform,
                'is_valid': False,
                'fetched_at': now,
                'expires_at': now + timedelta(days=1),
            }
        )
        raise ValidationError(str(e))
