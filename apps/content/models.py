"""
apps/content/models.py

SourceContent model for tracking original posts/pages where abuse occurred.
Full implementation in Module 1.7.
"""
import uuid

from django.db import models


class SourceContent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    url = models.URLField(max_length=2000, blank=True, null=True)
    platform = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Source Content"

    def __str__(self):
        return f"Content {self.id} on {self.platform}"
