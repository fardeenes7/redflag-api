"""
apps/search/services.py

Search service — PostgreSQL full-text search + trigram similarity.
Module 1.3 — Search System.
"""
from django.contrib.postgres.search import (
    TrigramSimilarity,
    SearchVector,
    SearchQuery,
    SearchRank,
)
from django.db.models import F, FloatField, ExpressionWrapper

from apps.profiles.models import ReportedProfile


def search_profiles(query: str, platform: str | None = None, limit: int = 20):
    """
    Search ReportedProfiles using a combination of:
      - PostgreSQL trigram similarity (pg_trgm) for fuzzy name/username matching
      - Full-text search rank for keyword relevance

    Combined score = similarity * 0.4 + fts_rank * 0.6

    Only 'active' profiles are returned. Results are ordered by relevance descending.

    Args:
        query:    The search string (min 2 characters).
        platform: Optional platform filter ('facebook', 'instagram', 'twitter', 'other').
                  Pass None or 'all' to search across all platforms.
        limit:    Maximum number of results to return (default 20).

    Returns:
        QuerySet of ReportedProfile annotated with combined_score.

    Raises:
        ValueError: if query is shorter than 2 characters.
    """
    if len(query.strip()) < 2:
        raise ValueError("Query must be at least 2 characters.")

    qs = ReportedProfile.objects.filter(status='active')

    if platform and platform != 'all':
        qs = qs.filter(platform=platform)

    # Trigram similarity — average of username and display name similarity
    trgm_username = TrigramSimilarity('platform_username', query)
    trgm_display = TrigramSimilarity('display_name', query)
    similarity_expr = ExpressionWrapper(
        trgm_username * 0.5 + trgm_display * 0.5,
        output_field=FloatField(),
    )

    # Full-text search rank
    search_vector = SearchVector('platform_username', 'display_name')
    search_query = SearchQuery(query)
    fts_rank_expr = SearchRank(search_vector, search_query)

    # Combined score
    combined_score_expr = ExpressionWrapper(
        F('similarity') * 0.4 + F('fts_rank') * 0.6,
        output_field=FloatField(),
    )

    qs = (
        qs
        .annotate(similarity=similarity_expr)
        .annotate(fts_rank=fts_rank_expr)
        .annotate(combined_score=combined_score_expr)
        .filter(combined_score__gt=0.05)
        .order_by('-combined_score')
    )

    return qs[:limit]
