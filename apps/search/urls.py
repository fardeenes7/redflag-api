from django.urls import path

from .views import SearchView, ContentSearchView

app_name = 'search'

urlpatterns = [
    path('', SearchView.as_view(), name='search'),
    path('content/', ContentSearchView.as_view(), name='search-content'),
]
