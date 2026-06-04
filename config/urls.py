from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/auth/', include('apps.accounts.urls')),
    path('api/v1/search/', include('apps.search.urls')),
    path('api/v1/reports/', include('apps.reports.urls')),
    path('api/v1/moderation/', include('apps.moderation.urls')),
    path('api/v1/content/', include('apps.content.urls')),
    path('api/v1/profiles/', include('apps.profiles.urls')),
    path('api/v1/appeals/', include('apps.appeals.urls')),
    path('api/v1/embeds/', include('apps.embeds.urls')),

    # OpenAPI 3 documentation with Swagger UI
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
