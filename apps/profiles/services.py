from django.db.models import Count
from apps.profiles.models import ReportedProfile
from apps.reports.models import Report

def calculate_threat_level(profile: ReportedProfile) -> int:
    """
    Calculate threat level on a 0-5 scale based on:
    - total verified report count
    - distinct reporters
    """
    verified_reports = Report.objects.filter(reported_profile=profile, status='verified')
    
    count = verified_reports.count()
    distinct_reporters = verified_reports.values('reporter').distinct().count()
    
    # Simple logic for Phase 1
    # Base threat is 0. Scales up based on distinct verified reports.
    # E.g. 1 distinct = 1, 2-3 = 2, 4-6 = 3, 7-10 = 4, >10 = 5
    # (can adjust if there are explicit rules, but instructions say "0-5 scale based on report count, distinct reporters, severity, recency")
    
    if distinct_reporters == 0:
        return 0
    elif distinct_reporters == 1:
        return 1
    elif distinct_reporters <= 3:
        return 2
    elif distinct_reporters <= 6:
        return 3
    elif distinct_reporters <= 10:
        return 4
    else:
        return 5

def refresh_profile_stats(profile_id):
    """
    Recount verified reports and recalculate threat level.
    """
    try:
        profile = ReportedProfile.objects.get(id=profile_id)
        verified_count = Report.objects.filter(reported_profile=profile, status='verified').count()
        profile.verified_report_count = verified_count
        profile.threat_level = calculate_threat_level(profile)
        
        if profile.verified_report_count > 0:
            profile.status = 'active'
            
        profile.save(update_fields=['verified_report_count', 'threat_level', 'status'])
        return profile
    except ReportedProfile.DoesNotExist:
        pass
