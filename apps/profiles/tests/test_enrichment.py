import io

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image
from rest_framework import status
from rest_framework.test import APIClient

from apps.profiles.models import ProfileEnrichment, ReportedProfile

User = get_user_model()

def create_test_image():
    file = io.BytesIO()
    image = Image.new('RGB', (100, 100), color='red')
    image.save(file, 'jpeg')
    file.seek(0)
    return SimpleUploadedFile("test.jpg", file.read(), content_type="image/jpeg")

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def auth_client(api_client):
    user = User.objects.create_user(email='test@example.com', password='password123')
    api_client.force_authenticate(user=user)
    return api_client, user

@pytest.fixture
def profile_factory():
    def create_profile(platform_username):
        return ReportedProfile.objects.create(
            platform='facebook',
            platform_username=platform_username,
            display_name='Test User',
            status='active'
        )
    return create_profile

@pytest.mark.django_db
def test_enrichment_submission_creates_pending_record(auth_client, profile_factory):
    client, user = auth_client
    profile = profile_factory('user1')

    url = reverse('profiles:profile-enrich', kwargs={'id': profile.id})
    data = {
        'field_name': 'platform_link',
        'platform': 'instagram',
        'value_text': 'https://instagram.com/user1',
        'reason': 'I found their instagram account via their facebook.'
    }
    response = client.post(url, data)
    assert response.status_code == status.HTTP_201_CREATED, response.data

    enrichment = ProfileEnrichment.objects.get(id=response.data['id'] if 'id' in response.data else ProfileEnrichment.objects.first().id)
    assert enrichment.status == 'pending'
    assert enrichment.submitted_by == user

@pytest.mark.django_db
def test_enrichment_invalid_field_name_returns_400(auth_client, profile_factory):
    client, user = auth_client
    profile = profile_factory('user2')

    url = reverse('profiles:profile-enrich', kwargs={'id': profile.id})
    data = {
        'field_name': 'invalid_field',
        'reason': 'This should fail.'
    }
    response = client.post(url, data)
    assert response.status_code == status.HTTP_400_BAD_REQUEST

@pytest.mark.django_db
def test_merge_suggestion_same_profile_twice_returns_400(auth_client, profile_factory):
    client, user = auth_client
    profile = profile_factory('user3')

    url = reverse('profiles:suggest-merge')
    data = {
        'profile_a': profile.id,
        'profile_b': profile.id,
        'reason': 'They are the same person'
    }
    response = client.post(url, data)
    assert response.status_code == status.HTTP_400_BAD_REQUEST

@pytest.mark.django_db
def test_merge_suggestion_non_existent_profiles_returns_400(auth_client):
    client, user = auth_client

    import uuid
    url = reverse('profiles:suggest-merge')
    data = {
        'profile_a': uuid.uuid4(),
        'profile_b': uuid.uuid4(),
        'reason': 'They are the same person'
    }
    response = client.post(url, data)
    assert response.status_code == status.HTTP_400_BAD_REQUEST # Because of DRF relation validation

@pytest.mark.django_db
def test_user_can_only_see_own_submissions(auth_client, profile_factory):
    client, user = auth_client
    profile_a = profile_factory('user_a')
    profile_b = profile_factory('user_b')

    # Create submission for user 1
    ProfileEnrichment.objects.create(
        profile=profile_a,
        submitted_by=user,
        field_name='display_name',
        value_text='New Name',
        reason='Some reason here.'
    )

    # Create submission for user 2
    user2 = User.objects.create_user(email='test2@example.com', password='password123')
    ProfileEnrichment.objects.create(
        profile=profile_b,
        submitted_by=user2,
        field_name='display_name',
        value_text='New Name 2',
        reason='Some reason here.'
    )

    url = reverse('profiles:my-enrichments')
    response = client.get(url)

    assert response.status_code == status.HTTP_200_OK
    assert len(response.data['results']) == 1
    assert response.data['results'][0]['value_text'] == 'New Name'

@pytest.mark.django_db
def test_rate_limiting_enrichment(auth_client, profile_factory):
    client, user = auth_client
    profile = profile_factory('rate_limit_test')

    url = reverse('profiles:profile-enrich', kwargs={'id': profile.id})
    data = {
        'field_name': 'display_name',
        'value_text': 'Name',
        'reason': 'Some reason here.'
    }

    # Send 5 requests (should pass)
    for _ in range(5):
        response = client.post(url, data)
        assert response.status_code == status.HTTP_201_CREATED, response.data

    # 6th request should fail
    response = client.post(url, data)
    assert response.status_code == status.HTTP_429_TOO_MANY_REQUESTS

