"""
apps/search/urls.py

URL patterns for the search app.
Module 1.3 — Search System.
"""
from django.urls import path

from .views import SearchView

app_name = 'search'

urlpatterns = [
    path('', SearchView.as_view(), name='search'),
]
