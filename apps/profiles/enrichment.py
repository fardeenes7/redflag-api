import urllib.parse

from apps.profiles.models import ProfileEnrichment, ProfileLink


def apply_enrichment(enrichment: ProfileEnrichment):
    """
    Called when admin approves an enrichment
    """
    profile = enrichment.profile

    if enrichment.field_name == 'platform_link':
        # Create new ProfileLink record on the profile
        ProfileLink.objects.create(
            profile=profile,
            platform=enrichment.platform,
            url=enrichment.value_text,
            # We don't have a specific platform username here, just use a default or parse
            platform_username=enrichment.value_text.split('/')[-1] if enrichment.value_text else ''
        )
    elif enrichment.field_name == 'profile_photo':
        # Update profile.profile_photo with new file
        if enrichment.value_file:
            profile.profile_photo = enrichment.value_file
            profile.save(update_fields=['profile_photo'])
            # dispatch task_process_profile_photo.delay() (Phase 3, no-op until then)
            # from apps.profiles.tasks import task_process_profile_photo
            # task_process_profile_photo.delay(profile.id)
    elif enrichment.field_name == 'display_name':
        # Update profile.display_name
        profile.display_name = enrichment.value_text
        profile.save(update_fields=['display_name'])
    elif enrichment.field_name == 'platform_username':
        # Update profile.platform_username (or add as ProfileLink)
        profile.platform_username = enrichment.value_text
        profile.save(update_fields=['platform_username'])

    # Audit log entry would go here, omitting unless required.

def validate_enrichment(enrichment: ProfileEnrichment) -> list[str]:
    """
    Check for duplicate platform links (link already exists?)
    Check URL format for platform_link type
    Validate file type/size for profile_photo type
    Return list of warnings (non-blocking)
    """
    warnings = []

    if enrichment.field_name == 'platform_link':
        if not enrichment.value_text:
            warnings.append("URL is missing for platform link.")
        elif not enrichment.value_text.startswith(('http://', 'https://')):
            warnings.append("URL must start with http:// or https://.")
        else:
            parsed = urllib.parse.urlparse(enrichment.value_text)
            if not parsed.netloc:
                warnings.append("Invalid URL format.")

        # Check duplicate
        if ProfileLink.objects.filter(profile=enrichment.profile, url=enrichment.value_text).exists():
            warnings.append("This platform link already exists for this profile.")

    elif enrichment.field_name == 'profile_photo':
        if not enrichment.value_file:
            warnings.append("No file provided for profile photo.")
        else:
            # Check size, type
            if enrichment.value_file.size > 5 * 1024 * 1024:
                warnings.append("File size exceeds 5MB.")
            if not enrichment.value_file.name.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
                warnings.append("Unsupported file type. Use PNG, JPG, or WebP.")

    elif enrichment.field_name == 'display_name':
        if not enrichment.value_text:
            warnings.append("Display name cannot be empty.")

    elif enrichment.field_name == 'platform_username':
        if not enrichment.value_text:
            warnings.append("Platform username cannot be empty.")

    return warnings
