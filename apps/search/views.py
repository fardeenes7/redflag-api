"""
apps/search/views.py

Search API view — public, unauthenticated, rate-limited.
Module 1.3 — Search System.
"""
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from .serializers import SearchResultSerializer
from .services import search_profiles


class SearchView(APIView):
    """
    GET /api/v1/search/?q=<query>&platform=<platform>&page=<n>

    Public, unauthenticated search across active ReportedProfiles.
    Uses PostgreSQL pg_trgm + full-text search for fuzzy matching.

    Query params:
        q        — search string (required, min 2 characters)
        platform — platform filter: 'facebook', 'instagram', 'twitter', 'other', or 'all' (default)
        page     — page number (default 1, 20 results per page)
    """
    permission_classes = [AllowAny]
    throttle_classes = [AnonRateThrottle]

    def get(self, request):
        q = request.query_params.get('q', '').strip()
        platform = request.query_params.get('platform', 'all').strip()

        # Handle URL lookup
        if q.startswith('http://') or q.startswith('https://'):
            import hashlib

            from apps.content.models import SourceContent
            from apps.content.services import normalize_url

            normalized_url = normalize_url(q)
            url_hash = hashlib.sha256(normalized_url.encode('utf-8')).hexdigest()
            source = SourceContent.objects.filter(url_hash=url_hash).first()

            if source:
                from apps.content.serializers import SourceContentSerializer
                serializer = SourceContentSerializer(source)
                return Response({
                    "type": "content",
                    "result": serializer.data
                })
            else:
                return Response({
                    "type": "content",
                    "result": None
                })

        # Validate query length
        if not q or len(q) < 2:
            return Response(
                {"error": "Query must be at least 2 characters."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Sanitize platform param
        valid_platforms = {'all', 'facebook', 'instagram', 'twitter', 'other'}
        if platform not in valid_platforms:
            platform = 'all'

        # Pagination
        try:
            page = max(1, int(request.query_params.get('page', 1)))
        except (ValueError, TypeError):
            page = 1

        page_size = 20
        limit = page_size * page  # fetch up to current page's worth

        try:
            results_qs = search_profiles(query=q, platform=platform, limit=limit)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        # Slice for the current page
        offset = (page - 1) * page_size
        page_results = list(results_qs)[offset:offset + page_size]

        serializer = SearchResultSerializer(
            page_results,
            many=True,
            context={'request': request},
        )

        return Response({
            "count": len(page_results),
            "page": page,
            "results": serializer.data,
        })

class ContentSearchView(APIView):
    """
    GET /api/v1/search/content/?q=<query>&platform=<platform>&page=<n>
    """
    permission_classes = [AllowAny]
    throttle_classes = [AnonRateThrottle]

    def get(self, request):
        q = request.query_params.get('q', '').strip()
        platform = request.query_params.get('platform', 'all').strip()
        
        try:
            page = max(1, int(request.query_params.get('page', 1)))
        except (ValueError, TypeError):
            page = 1
            
        page_size = 20
        offset = (page - 1) * page_size
        
        from apps.content.models import SourceContent
        from django.db.models import Q
        
        qs = SourceContent.objects.all()
        
        if q:
            qs = qs.filter(
                Q(url__icontains=q) | 
                Q(title__icontains=q) | 
                Q(author_username__icontains=q) | 
                Q(raw_text__icontains=q)
            )
            
        if platform and platform != 'all':
            qs = qs.filter(platform=platform)
            
        qs = qs.order_by('-created_at')
        
        total_count = qs.count()
        page_results = list(qs[offset:offset + page_size])
        
        from apps.content.serializers import SourceContentSerializer
        serializer = SourceContentSerializer(page_results, many=True)
        
        return Response({
            "count": total_count,
            "page": page,
            "results": serializer.data,
        })
