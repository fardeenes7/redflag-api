import hashlib
from urllib.parse import unquote
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from django.db.models import Prefetch

from apps.content.models import SourceContent
from apps.content.serializers import (
    SourceContentDetailSerializer,
    ContentReportSerializer,
    SourceContentSerializer
)
from apps.content.services import normalize_url
from apps.reports.models import Report

class SourceContentDetailView(generics.RetrieveAPIView):
    queryset = SourceContent.objects.all()
    serializer_class = SourceContentDetailSerializer
    permission_classes = [permissions.AllowAny]


class SourceContentReportsView(generics.ListAPIView):
    serializer_class = ContentReportSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        content_id = self.kwargs['pk']
        return Report.objects.filter(
            source_content_id=content_id, 
            status='verified'
        ).prefetch_related('evidence').order_by('-created_at')


class SourceContentLookupView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, *args, **kwargs):
        url = request.query_params.get('url')
        if not url:
            return Response({'error': 'URL parameter is required'}, status=status.HTTP_400_BAD_REQUEST)
            
        decoded_url = unquote(url)
        normalized_url = normalize_url(decoded_url)
        url_hash = hashlib.sha256(normalized_url.encode('utf-8')).hexdigest()
        
        source = SourceContent.objects.filter(url_hash=url_hash).first()
        if not source:
            return Response({'error': 'Not found'}, status=status.HTTP_404_NOT_FOUND)
            
        serializer = SourceContentSerializer(source)
        return Response(serializer.data)


class ProfileEvidenceView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def get(self, request, pk, *args, **kwargs):
        reports = Report.objects.filter(
            reported_profile_id=pk,
            status='verified'
        ).select_related('source_content').prefetch_related('evidence').order_by('-created_at')
        
        # Group by source_content
        grouped_evidence = {}
        standalone_reports = []
        
        for report in reports:
            report_data = ContentReportSerializer(report).data
            source = report.source_content
            
            if source:
                source_id = str(source.id)
                if source_id not in grouped_evidence:
                    grouped_evidence[source_id] = {
                        'source': SourceContentSerializer(source).data,
                        'reports': []
                    }
                grouped_evidence[source_id]['reports'].append(report_data)
            else:
                standalone_reports.append(report_data)
                
        return Response({
            'grouped_by_source': list(grouped_evidence.values()),
            'standalone': standalone_reports
        })
