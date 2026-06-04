import pytest
from unittest.mock import patch, MagicMock
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth import get_user_model

from apps.embeds.models import EmbedCache
from apps.embeds.services import validate_social_url, fetch_oembed, get_or_fetch_embed, OEmbedFetchError
from apps.embeds.tasks import task_refresh_expired_embeds

User = get_user_model()

@pytest.fixture
def auth_client():
    client = APIClient()
    user = User.objects.create(email='test@example.com')
    client.force_authenticate(user=user)
    return client

def test_validate_social_url():
    assert validate_social_url('https://www.facebook.com/post/123')[0] is True
    assert validate_social_url('https://www.instagram.com/p/123')[0] is True
    assert validate_social_url('https://twitter.com/user/status/123')[0] is True
    assert validate_social_url('https://x.com/user/status/123')[0] is True
    assert validate_social_url('https://www.google.com')[0] is False

@patch('apps.embeds.services.requests.get')
def test_fetch_oembed_success(mock_get):
    mock_response = MagicMock()
    mock_response.json.return_value = {
        'html': '<div>FB Post</div>',
        'author_name': 'Test User',
        'thumbnail_url': 'http://example.com/thumb.jpg',
    }
    mock_get.return_value = mock_response

    result = fetch_oembed('https://www.facebook.com/post/123')
    
    assert result['html'] == '<div>FB Post</div>'
    assert result['author_name'] == 'Test User'

@patch('apps.embeds.services.requests.get')
@pytest.mark.django_db
def test_get_or_fetch_embed_caching(mock_get):
    mock_response = MagicMock()
    mock_response.json.return_value = {
        'html': '<div>Test</div>'
    }
    mock_get.return_value = mock_response

    url = 'https://twitter.com/user/status/123'
    embed1 = get_or_fetch_embed(url)
    
    assert mock_get.call_count == 1
    assert embed1.oembed_html == '<div>Test</div>'
    
    # Second call should not trigger requests.get
    embed2 = get_or_fetch_embed(url)
    assert mock_get.call_count == 1
    assert embed1.id == embed2.id

@patch('apps.embeds.services.requests.get')
@pytest.mark.django_db
def test_embed_preview_view(mock_get, auth_client):
    mock_response = MagicMock()
    mock_response.json.return_value = {
        'html': '<div>Preview</div>'
    }
    mock_get.return_value = mock_response

    url = reverse('embed-preview')
    response = auth_client.post(url, {'url': 'https://www.instagram.com/p/123'})
    
    assert response.status_code == status.HTTP_200_OK
    assert response.data['oembed_html'] == '<div>Preview</div>'

@pytest.mark.django_db
def test_embed_preview_invalid_url(auth_client):
    url = reverse('embed-preview')
    response = auth_client.post(url, {'url': 'https://example.com'})
    
    assert response.status_code == status.HTTP_400_BAD_REQUEST

@patch('apps.embeds.services.requests.get')
@pytest.mark.django_db
def test_task_refresh_expired_embeds(mock_get):
    # Setup expired embed
    old_date = timezone.now() - timedelta(days=35)
    embed = EmbedCache.objects.create(
        original_url='https://twitter.com/user/status/123',
        platform='twitter',
        fetched_at=old_date
    )
    # Actually fetched_at is auto_now_add, need to update it
    EmbedCache.objects.filter(id=embed.id).update(fetched_at=old_date)
    
    mock_response = MagicMock()
    mock_response.json.return_value = {'html': '<div>New HTML</div>'}
    mock_get.return_value = mock_response

    task_refresh_expired_embeds()

    embed.refresh_from_db()
    assert embed.oembed_html == '<div>New HTML</div>'
