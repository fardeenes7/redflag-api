from django.contrib import admin
from django.db import models
from django.utils import timezone
from django.utils.html import format_html

from apps.accounts.services import record_report_outcome
from apps.profiles.enrichment import apply_enrichment
from apps.profiles.models import MergeSuggestion, ProfileEnrichment, ReportedProfile
from apps.profiles.tasks import task_refresh_profile_stats
from apps.reports.models import Report, ReportEvidence


class ReportEvidenceInline(admin.TabularInline):
    model = ReportEvidence
    extra = 0
    readonly_fields = ('evidence_type', 'file_preview', 'url', 'raw_text')
    fields = ('evidence_type', 'file_preview', 'url', 'raw_text')

    def file_preview(self, obj):
        if obj.file:
            return format_html('<img src="{}" style="max-height: 100px;"/>', obj.file.url)
        return ""
    file_preview.short_description = 'Preview'


class ReportInline(admin.TabularInline):
    model = Report
    extra = 0
    readonly_fields = ('reporter', 'platform', 'abuse_type', 'status', 'created_at')
    fields = ('reporter', 'platform', 'abuse_type', 'status', 'created_at')
    show_change_link = True


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ('id', 'reporter_email', 'reputation_badge', 'triage_priority_badge', 'reported_username', 'platform', 'abuse_type', 'status', 'created_at')
    list_filter = ('status', 'platform', 'abuse_type', 'triage_priority', 'created_at')
    search_fields = ('reported_username', 'reporter__email')
    readonly_fields = ('reporter', 'triage_priority', 'created_at', 'updated_at', 'reviewed_at', 'moderator')
    inlines = [ReportEvidenceInline]
    actions = ['mark_verified', 'mark_rejected', 'assign_to_me']

    def reporter_email(self, obj):
        return obj.reporter.email if obj.reporter else None
    reporter_email.short_description = 'Reporter Email'

    def reputation_badge(self, obj):
        score = obj.reporter.reputation_score
        if score >= 80:
            color = 'green'
            label = 'Trusted'
        elif score >= 30:
            color = 'orange'
            label = 'Normal'
        else:
            color = 'red'
            label = 'Low Cred'
        return format_html(
            '<span style="color: {}; font-weight: bold;">{} ({})</span>',
            color, label, score
        )
    reputation_badge.short_description = 'Reputation'

    def triage_priority_badge(self, obj):
        priority = obj.triage_priority
        colors = {'high': 'red', 'normal': 'black', 'low': 'gray'}
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            colors.get(priority, 'black'), priority.upper()
        )
    triage_priority_badge.short_description = 'Priority'

    def get_queryset(self, request):
        # Sort by priority and then by creation date
        qs = super().get_queryset(request)
        return qs.order_by(
            models.Case(
                models.When(triage_priority='high', then=models.Value(1)),
                models.When(triage_priority='normal', then=models.Value(2)),
                models.When(triage_priority='low', then=models.Value(3)),
                default=models.Value(4),
                output_field=models.IntegerField(),
            ),
            '-created_at'
        )

    @admin.action(description='Mark selected reports as Verified')
    def mark_verified(self, request, queryset):
        for report in queryset:
            report.status = 'verified'
            report.moderator = request.user
            report.reviewed_at = timezone.now()

            # Link or create profile
            if not report.reported_profile:
                profile, created = ReportedProfile.objects.get_or_create(
                    platform=report.platform,
                    platform_username=report.reported_username,
                    defaults={'display_name': report.reported_username}
                )
                report.reported_profile = profile

            report.save()

            # Update reporter reputation
            record_report_outcome(report.reporter, 'verified')

            # Recalculate stats
            if report.reported_profile:
                task_refresh_profile_stats.delay(report.reported_profile.id)

        self.message_user(request, f"{queryset.count()} reports marked as verified.")

    @admin.action(description='Mark selected reports as Rejected')
    def mark_rejected(self, request, queryset):
        for report in queryset:
            report.status = 'rejected'
            report.moderator = request.user
            report.reviewed_at = timezone.now()
            report.save()

            # Update reporter reputation
            record_report_outcome(report.reporter, 'rejected')

            if report.reported_profile:
                task_refresh_profile_stats.delay(report.reported_profile.id)

        self.message_user(request, f"{queryset.count()} reports marked as rejected.")

    @admin.action(description='Assign selected reports to me')
    def assign_to_me(self, request, queryset):
        queryset.update(moderator=request.user, status='under_review')
        self.message_user(request, f"{queryset.count()} reports assigned to you.")







@admin.register(ProfileEnrichment)
class ProfileEnrichmentAdmin(admin.ModelAdmin):
    list_display = ('profile_link_display', 'field_name', 'platform', 'submitted_by', 'status', 'created_at')
    list_filter = ('status', 'field_name', 'platform', 'created_at')
    search_fields = ('profile__display_name', 'profile__platform_username')
    readonly_fields = ('submitted_by', 'profile', 'created_at')
    actions = ['approve_enrichment', 'reject_enrichment']

    def profile_link_display(self, obj):
        # We assume profiles app has ReportedProfile registered or we just render the __str__
        return obj.profile
    profile_link_display.short_description = 'Profile'

    @admin.action(description='Approve selected enrichments')
    def approve_enrichment(self, request, queryset):
        count = 0
        for enrichment in queryset.filter(status='pending'):
            apply_enrichment(enrichment)
            enrichment.status = 'approved'
            enrichment.reviewer = request.user
            enrichment.reviewed_at = timezone.now()
            enrichment.save()
            count += 1
        self.message_user(request, f"{count} enrichments approved.")

    @admin.action(description='Reject selected enrichments')
    def reject_enrichment(self, request, queryset):
        count = queryset.filter(status='pending').update(
            status='rejected',
            reviewer=request.user,
            reviewed_at=timezone.now()
        )
        self.message_user(request, f"{count} enrichments rejected.")

@admin.register(MergeSuggestion)
class MergeSuggestionAdmin(admin.ModelAdmin):
    list_display = ('profile_a', 'profile_b', 'suggested_by', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    readonly_fields = ('profile_a', 'profile_b', 'suggested_by', 'created_at')
    actions = ['approve_and_merge', 'reject_suggestion']

    @admin.action(description='Approve and Merge')
    def approve_and_merge(self, request, queryset):
        count = 0
        for suggestion in queryset.filter(status='pending'):
            # Phase 3 will handle true merging
            suggestion.status = 'merged'
            suggestion.reviewer = request.user
            suggestion.reviewed_at = timezone.now()
            suggestion.save()
            count += 1
        self.message_user(request, f"{count} suggestions merged.")

    @admin.action(description='Reject Suggestion')
    def reject_suggestion(self, request, queryset):
        count = queryset.filter(status='pending').update(
            status='rejected',
            reviewer=request.user,
            reviewed_at=timezone.now()
        )
        self.message_user(request, f"{count} suggestions rejected.")
