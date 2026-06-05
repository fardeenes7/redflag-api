from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.appeals.views import AppealViewSet

router = DefaultRouter()
router.register(r'', AppealViewSet, basename='appeal')

urlpatterns = [
    path('', include(router.urls)),
]
