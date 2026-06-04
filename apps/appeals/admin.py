from django.contrib import admin
from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from apps.appeals.models import Appeal
from apps.reports.models import Report


class AppealAdminForm(forms.ModelForm):
    class Meta:
        model = Appeal
        fields = '__all__'

    def clean_reviewer(self):
        reviewer = self.cleaned_data.get('reviewer')
        profile = self.cleaned_data.get('profile')
        
        if reviewer and profile:
            # Check if this reviewer moderated any reports for this profile
            original_moderators = Report.objects.filter(
                reported_profile=profile,
                status='verified'
            ).values_list('moderator', flat=True).distinct()
            
            if reviewer.id in original_moderators:
                raise ValidationError("Reviewer must be different from the original report moderator.")
        
        return reviewer


@admin.register(Appeal)
class AppealAdmin(admin.ModelAdmin):
    form = AppealAdminForm
    list_display = ('profile', 'appellant_email', 'status', 'reviewer', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('appellant_email', 'appellant_name', 'profile__display_name')
    readonly_fields = ('created_at', 'updated_at', 'reviewed_at')
    
    actions = ['assign_to_me']

    def assign_to_me(self, request, queryset):
        # We need to validate each one
        updated_count = 0
        for appeal in queryset:
            # Check if current admin moderated any reports for this profile
            original_moderators = Report.objects.filter(
                reported_profile=appeal.profile,
                status='verified'
            ).values_list('moderator', flat=True).distinct()
            
            if request.user.id in original_moderators:
                self.message_user(request, f"Cannot assign appeal {appeal.id} to you as you moderated the original reports.", level='error')
                continue
            
            appeal.reviewer = request.user
            appeal.status = 'under_review'
            appeal.save()
            updated_count += 1
            
        if updated_count:
            self.message_user(request, f"Successfully assigned {updated_count} appeals to yourself.")
    
    assign_to_me.short_description = "Assign selected appeals to me"

    def save_model(self, request, obj, form, change):
        if 'status' in form.changed_data and obj.status in ['upheld', 'overturned', 'partially_overturned']:
            obj.reviewed_at = timezone.now()
            obj.reviewer = request.user
            
            # Action on profile
            if obj.status == 'overturned':
                profile = obj.profile
                profile.status = 'removed'
                profile.threat_level = 0
                profile.save()
                
        super().save_model(request, obj, form, change)
