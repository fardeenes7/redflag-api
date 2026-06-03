from celery import shared_task

from apps.profiles.services import refresh_profile_stats


@shared_task
def task_refresh_profile_stats(profile_id):
    """
    Async version of refresh_profile_stats.
    """
    refresh_profile_stats(profile_id)
