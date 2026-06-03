from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone

from apps.reports.models import Report, ReportEvidence
from apps.profiles.models import ReportedProfile
from apps.profiles.tasks import task_refresh_profile_stats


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
    list_display = ('id', 'reporter_email', 'reported_username', 'platform', 'abuse_type', 'status', 'created_at')
    list_filter = ('status', 'platform', 'abuse_type', 'created_at')
    search_fields = ('reported_username', 'reporter__email')
    readonly_fields = ('reporter', 'created_at', 'updated_at', 'reviewed_at', 'moderator')
    inlines = [ReportEvidenceInline]
    actions = ['mark_verified', 'mark_rejected', 'assign_to_me']

    def reporter_email(self, obj):
        return obj.reporter.email if obj.reporter else None
    reporter_email.short_description = 'Reporter Email'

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
            
            if report.reported_profile:
                task_refresh_profile_stats.delay(report.reported_profile.id)

        self.message_user(request, f"{queryset.count()} reports marked as rejected.")

    @admin.action(description='Assign selected reports to me')
    def assign_to_me(self, request, queryset):
        queryset.update(moderator=request.user, status='under_review')
        self.message_user(request, f"{queryset.count()} reports assigned to you.")




