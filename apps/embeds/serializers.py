from rest_framework import serializers

from .models import EmbedCache


class EmbedPreviewSerializer(serializers.Serializer):
    url = serializers.URLField()
    platform = serializers.CharField(required=False)
    oembed_html = serializers.CharField(required=False)
    author_name = serializers.CharField(required=False)
    thumbnail_url = serializers.URLField(required=False)

class EmbedCacheSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmbedCache
        fields = ['id', 'original_url', 'platform', 'oembed_html', 'author_name', 'thumbnail_url', 'is_valid', 'fetched_at']
