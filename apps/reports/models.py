import uuid

from django.conf import settings
from django.db import models

from apps.reports.storage import evidence_upload_path, validate_evidence_file

REPORT_TYPE_CHOICES = (
    ('screenshot', 'Screenshot'),
    ('link', 'Link'),
    ('text', 'Text'),
)

ABUSE_TYPE_CHOICES = (
    ('harassment', 'Harassment'),
    ('threat', 'Threat'),
    ('hate_speech', 'Hate Speech'),
    ('doxxing', 'Doxxing'),
    ('stalking', 'Stalking'),
    ('sexual', 'Sexual'),
    ('other', 'Other'),
)

STATUS_CHOICES = (
    ('pending', 'Pending'),
    ('under_review', 'Under Review'),
    ('verified', 'Verified'),
    ('rejected', 'Rejected'),
)

EVIDENCE_TYPE_CHOICES = (
    ('screenshot', 'Screenshot'),
    ('url', 'URL'),
    ('raw_text', 'Raw Text'),
)

class Report(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reports_filed')
    reported_profile = models.ForeignKey('profiles.ReportedProfile', on_delete=models.SET_NULL, null=True, blank=True, related_name='reports')
    source_content = models.ForeignKey('content.SourceContent', on_delete=models.SET_NULL, null=True, blank=True, related_name='reports')
    report_type = models.CharField(max_length=20, choices=REPORT_TYPE_CHOICES)
    abuse_type = models.CharField(max_length=20, choices=ABUSE_TYPE_CHOICES)
    description = models.TextField(max_length=2000)
    platform = models.CharField(max_length=100)
    reported_username = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    triage_priority = models.CharField(
        max_length=10,
        choices=(('low', 'Low'), ('normal', 'Normal'), ('high', 'High')),
        default='normal'
    )
    moderator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='moderated_reports')
    moderator_notes = models.TextField(blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.pk:  # New report
            from apps.accounts.services import get_triage_priority
            self.triage_priority = get_triage_priority(self)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Report {self.id} on {self.platform}"

class ReportEvidence(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name='evidence')
    evidence_type = models.CharField(max_length=20, choices=EVIDENCE_TYPE_CHOICES)
    file = models.FileField(upload_to=evidence_upload_path, validators=[validate_evidence_file], null=True, blank=True)
    url = models.URLField(max_length=2000, null=True, blank=True)
    raw_text = models.TextField(blank=True)
    
    # Screenshot fields (Phase 2)
    embed_cache = models.ForeignKey('embeds.EmbedCache', on_delete=models.SET_NULL, null=True, blank=True)
    screenshot_path = models.CharField(max_length=1000, null=True, blank=True)
    screenshot_captured_at = models.DateTimeField(null=True, blank=True)
    
    PROCESSING_STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('done', 'Done'),
        ('failed', 'Failed'),
    )
    processing_status = models.CharField(max_length=20, choices=PROCESSING_STATUS_CHOICES, default='pending')

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.file:
            from apps.reports.storage import strip_exif
            strip_exif(self.file.path)

    def __str__(self):
        return f"Evidence {self.id} for Report {self.report_id}"
