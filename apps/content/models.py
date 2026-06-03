import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _

class SourceContent(models.Model):
    PLATFORM_CHOICES = [
        ('facebook', 'Facebook'),
        ('instagram', 'Instagram'),
        ('twitter', 'Twitter'),
        ('other', 'Other'),
    ]

    CONTENT_TYPE_CHOICES = [
        ('post', 'Post'),
        ('comment', 'Comment'),
        ('story', 'Story'),
        ('reel', 'Reel'),
        ('message_thread', 'Message Thread'),
        ('other', 'Other'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    url = models.URLField(max_length=2000, unique=True, db_index=True)
    url_hash = models.CharField(max_length=64, unique=True, db_index=True)
    platform = models.CharField(max_length=50, choices=PLATFORM_CHOICES)
    content_type = models.CharField(max_length=50, choices=CONTENT_TYPE_CHOICES)
    title = models.CharField(max_length=500, blank=True, null=True)
    author_username = models.CharField(max_length=255, blank=True, null=True)
    author_display_name = models.CharField(max_length=255, blank=True, null=True)
    embed_html = models.TextField(blank=True, null=True)
    screenshot_path = models.CharField(max_length=1000, blank=True, null=True)
    raw_text = models.TextField(blank=True, null=True)
    total_reports = models.IntegerField(default=0)
    total_verified_reports = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Source Content"
        indexes = [
            models.Index(fields=['platform', 'created_at']),
        ]

    def __str__(self):
        return f"{self.platform} {self.content_type} - {self.author_username or 'unknown'}"
