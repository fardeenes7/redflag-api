import uuid

from django.db import models

PLATFORM_CHOICES = [
    ('facebook', 'Facebook'),
    ('instagram', 'Instagram'),
    ('twitter', 'Twitter'),
    ('other', 'Other'),
]

class EmbedCache(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    original_url = models.URLField(max_length=2000, unique=True, db_index=True)
    platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES)
    oembed_html = models.TextField(null=True, blank=True)
    oembed_json = models.JSONField(null=True, blank=True)
    thumbnail_url = models.URLField(max_length=2000, null=True, blank=True)
    author_name = models.CharField(max_length=255, null=True, blank=True)
    author_url = models.URLField(max_length=2000, null=True, blank=True)
    is_valid = models.BooleanField(default=True)
    fetched_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Embed Cache'
        verbose_name_plural = 'Embed Caches'

    def __str__(self):
        return f"{self.platform} - {self.original_url}"
