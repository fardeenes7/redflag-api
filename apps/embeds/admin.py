from django.contrib import admin

from apps.embeds.models import EmbedCache


@admin.register(EmbedCache)
class EmbedCacheAdmin(admin.ModelAdmin):
    list_display = ('original_url', 'platform', 'is_valid', 'fetched_at', 'expires_at')
    list_filter = ('platform', 'is_valid')
    search_fields = ('original_url', 'author_name')
    readonly_fields = ('id', 'fetched_at', 'created_at', 'updated_at')
