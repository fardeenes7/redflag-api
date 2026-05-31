"""
apps/profiles/models.py

ReportedProfile and ProfileLink models.
Module 1.3 — Search System.
"""
import uuid
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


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
