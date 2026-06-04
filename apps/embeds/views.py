from rest_framework import views, generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError

from .models import EmbedCache
from .serializers import EmbedPreviewSerializer, EmbedCacheSerializer
from .services import get_or_fetch_embed, OEmbedFetchError

class EmbedPreviewView(views.APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request, *args, **kwargs):
        serializer = EmbedPreviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        url = serializer.validated_data['url']
        
        try:
            embed = get_or_fetch_embed(url)
            response_data = {
                'url': embed.original_url,
                'platform': embed.platform,
                'oembed_html': embed.oembed_html,
                'author_name': embed.author_name,
                'thumbnail_url': embed.thumbnail_url,
            }
            return Response(response_data, status=status.HTTP_200_OK)
        except ValidationError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except OEmbedFetchError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

class EmbedDetailView(generics.RetrieveAPIView):
    queryset = EmbedCache.objects.all()
    serializer_class = EmbedCacheSerializer
    permission_classes = [IsAuthenticated]
