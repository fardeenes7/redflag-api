from django.urls import path
from .views import EmbedPreviewView, EmbedDetailView

urlpatterns = [
    path('preview/', EmbedPreviewView.as_view(), name='embed-preview'),
    path('<uuid:pk>/', EmbedDetailView.as_view(), name='embed-detail'),
]
