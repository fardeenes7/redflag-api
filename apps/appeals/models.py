import uuid

from django.conf import settings
from django.db import models

from apps.profiles.models import ReportedProfile

APPEAL_STATUS_CHOICES = [
    ('submitted', 'Submitted'),
    ('under_review', 'Under Review'),
    ('upheld', 'Upheld'),
    ('overturned', 'Overturned'),
    ('partially_overturned', 'Partially Overturned'),
]

class Appeal(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(
        ReportedProfile,
        on_delete=models.CASCADE,
        related_name='appeals',
    )
    appellant_email = models.EmailField(help_text="Contact email for the person appealing")
    appellant_name = models.CharField(max_length=255)
    reason = models.TextField(max_length=5000)
    supporting_evidence = models.FileField(
        upload_to='appeals/evidence/',
        null=True,
        blank=True,
    )
    status = models.CharField(
        max_length=25,
        choices=APPEAL_STATUS_CHOICES,
        default='submitted',
        db_index=True,
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_appeals',
    )
    reviewer_notes = models.TextField(null=True, blank=True)
    resolution = models.TextField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Appeal'
        verbose_name_plural = 'Appeals'

    def __str__(self):
        return f"Appeal for {self.profile.display_name} ({self.status})"
