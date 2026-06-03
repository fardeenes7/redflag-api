"""
apps/profiles/models.py

ReportedProfile and ProfileLink models.
Module 1.3 — Search System.
"""
import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

PLATFORM_CHOICES = [
    ('facebook', 'Facebook'),
    ('instagram', 'Instagram'),
    ('twitter', 'Twitter'),
    ('other', 'Other'),
]

STATUS_CHOICES = [
    ('pending', 'Pending'),
    ('active', 'Active'),
    ('disputed', 'Disputed'),
    ('removed', 'Removed'),
]


class ReportedProfile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    platform = models.CharField(
        max_length=20,
        choices=PLATFORM_CHOICES,
        db_index=True,
    )
    platform_username = models.CharField(max_length=255, db_index=True)
    platform_user_id = models.CharField(max_length=255, null=True, blank=True)
    display_name = models.CharField(max_length=255)
    profile_photo = models.ImageField(
        upload_to='profiles/photos/',
        null=True,
        blank=True,
    )
    # pHash placeholder for Phase 3 image intelligence
    profile_photo_hash = models.BigIntegerField(null=True, blank=True)
    threat_level = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(5)],
    )
    verified_report_count = models.IntegerField(default=0)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-verified_report_count', '-threat_level']
        verbose_name = 'Reported Profile'
        verbose_name_plural = 'Reported Profiles'

    def __str__(self):
        return f"{self.display_name} (@{self.platform_username}) on {self.platform}"


class ProfileLink(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(
        ReportedProfile,
        on_delete=models.CASCADE,
        related_name='links',
    )
    platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES)
    platform_username = models.CharField(max_length=255)
    url = models.URLField(null=True, blank=True)

    class Meta:
        verbose_name = 'Profile Link'
        verbose_name_plural = 'Profile Links'

    def __str__(self):
        return f"{self.platform}:{self.platform_username}"



ENRICHMENT_FIELD_CHOICES = [
    ('platform_link', 'Platform Link'),
    ('profile_photo', 'Profile Photo'),
    ('display_name', 'Display Name'),
    ('platform_username', 'Platform Username'),
]

ENRICHMENT_STATUS_CHOICES = [
    ('pending', 'Pending'),
    ('approved', 'Approved'),
    ('rejected', 'Rejected'),
]

MERGE_STATUS_CHOICES = [
    ('pending', 'Pending'),
    ('approved', 'Approved'),
    ('rejected', 'Rejected'),
    ('merged', 'Merged'),
]

class ProfileEnrichment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(
        ReportedProfile,
        on_delete=models.CASCADE,
        related_name='enrichments',
    )
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='enrichment_submissions',
    )
    field_name = models.CharField(max_length=50, choices=ENRICHMENT_FIELD_CHOICES)
    platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES, null=True, blank=True)
    value_text = models.CharField(max_length=255, null=True, blank=True)
    value_file = models.FileField(upload_to='profiles/enrichment/', null=True, blank=True)
    reason = models.TextField(max_length=1000)
    status = models.CharField(max_length=20, choices=ENRICHMENT_STATUS_CHOICES, default='pending')
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='reviewed_enrichments',
    )
    reviewer_notes = models.TextField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Profile Enrichment'
        verbose_name_plural = 'Profile Enrichments'
        ordering = ['-created_at']

class MergeSuggestion(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile_a = models.ForeignKey(
        ReportedProfile,
        on_delete=models.CASCADE,
        related_name='merge_suggestions_a',
    )
    profile_b = models.ForeignKey(
        ReportedProfile,
        on_delete=models.CASCADE,
        related_name='merge_suggestions_b',
    )
    suggested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='merge_submissions',
    )
    reason = models.TextField(max_length=2000)
    supporting_evidence = models.FileField(upload_to='profiles/merge_evidence/', null=True, blank=True)
    status = models.CharField(max_length=20, choices=MERGE_STATUS_CHOICES, default='pending')
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='reviewed_merges',
    )
    reviewer_notes = models.TextField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Merge Suggestion'
        verbose_name_plural = 'Merge Suggestions'
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(check=~models.Q(profile_a=models.F('profile_b')), name='profile_a_neq_profile_b'),
            models.UniqueConstraint(fields=['profile_a', 'profile_b'], condition=models.Q(status='pending'), name='unique_pending_merge'),
        ]
