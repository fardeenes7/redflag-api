"""
apps/profiles/admin.py

Django Admin registration for ReportedProfile and ProfileLink.
"""
from django.contrib import admin

from apps.moderation.admin import ReportInline

from .models import ProfileLink, ReportedProfile


class ProfileLinkInline(admin.TabularInline):
    model = ProfileLink
    extra = 0
    fields = ['platform', 'platform_username', 'url']


@admin.register(ReportedProfile)
class ReportedProfileAdmin(admin.ModelAdmin):
    list_display = [
        'display_name', 'platform_username', 'platform',
        'threat_level', 'verified_report_count', 'status', 'created_at',
    ]
    list_filter = ['platform', 'status', 'threat_level', 'created_at']
    search_fields = ['display_name', 'platform_username', 'platform_user_id']
    readonly_fields = ['id', 'created_at', 'updated_at']
    inlines = [ProfileLinkInline, ReportInline]
    ordering = ['-verified_report_count', '-threat_level']


@admin.register(ProfileLink)
class ProfileLinkAdmin(admin.ModelAdmin):
    list_display = ['profile', 'platform', 'platform_username', 'url']
    list_filter = ['platform']
    search_fields = ['platform_username', 'profile__display_name']
