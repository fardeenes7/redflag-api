import pytest
import jwt
import datetime
from django.conf import settings
from rest_framework.test import APIClient
from django.urls import reverse
from apps.accounts.models import User

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def generate_jwt():
    def _generate(payload=None, expiry_delta=datetime.timedelta(hours=1), secret=None):
        secret = secret or getattr(settings, 'NEXTAUTH_SECRET', 'test_secret')
        if not getattr(settings, 'NEXTAUTH_SECRET', None):
            settings.NEXTAUTH_SECRET = 'test_secret'
            secret = 'test_secret'
            
        base_payload = {
            'email': 'test@example.com',
            'name': 'Test User',
            'picture': 'http://example.com/pic.jpg',
            'exp': datetime.datetime.utcnow() + expiry_delta
        }
        if payload:
            base_payload.update(payload)
            if payload.get('email') is None:
                del base_payload['email']
        return jwt.encode(base_payload, secret, algorithm='HS256')
    return _generate

@pytest.mark.django_db
def test_valid_jwt_authenticates_user(api_client, generate_jwt):
    User.objects.create(email='test@example.com', display_name='Old Name')
    token = generate_jwt()
    response = api_client.get(reverse('auth-me'), HTTP_AUTHORIZATION=f'Bearer {token}')
    assert response.status_code == 200
    assert response.data['email'] == 'test@example.com'

@pytest.mark.django_db
def test_expired_jwt_returns_401(api_client, generate_jwt):
    token = generate_jwt(expiry_delta=datetime.timedelta(hours=-1))
    response = api_client.get(reverse('auth-me'), HTTP_AUTHORIZATION=f'Bearer {token}')
    assert response.status_code == 401

@pytest.mark.django_db
def test_invalid_signature_returns_401(api_client, generate_jwt):
    token = generate_jwt(secret='wrong_secret')
    response = api_client.get(reverse('auth-me'), HTTP_AUTHORIZATION=f'Bearer {token}')
    assert response.status_code == 401

@pytest.mark.django_db
def test_missing_email_claim_returns_401(api_client, generate_jwt):
    token = generate_jwt(payload={'email': None})
    response = api_client.get(reverse('auth-me'), HTTP_AUTHORIZATION=f'Bearer {token}')
    assert response.status_code == 401

@pytest.mark.django_db
def test_auto_provision_creates_user(api_client, generate_jwt):
    assert User.objects.count() == 0
    token = generate_jwt()
    response = api_client.get(reverse('auth-me'), HTTP_AUTHORIZATION=f'Bearer {token}')
    assert response.status_code == 200
    assert User.objects.count() == 1
    user = User.objects.first()
    assert user.email == 'test@example.com'
    assert user.role == 'user'
    assert user.display_name == 'Test User'

@pytest.mark.django_db
def test_auto_provision_does_not_trust_role_in_token(api_client, generate_jwt):
    token = generate_jwt(payload={'role': 'admin'})
    response = api_client.get(reverse('auth-me'), HTTP_AUTHORIZATION=f'Bearer {token}')
    assert response.status_code == 200
    user = User.objects.first()
    assert user.role == 'user'

@pytest.mark.django_db
def test_me_endpoint_returns_current_user(api_client, generate_jwt):
    token = generate_jwt()
    response = api_client.get(reverse('auth-me'), HTTP_AUTHORIZATION=f'Bearer {token}')
    assert response.status_code == 200
    assert response.data['email'] == 'test@example.com'
    assert 'role' in response.data

@pytest.mark.django_db
def test_me_endpoint_unauthenticated_returns_401(api_client):
    response = api_client.get(reverse('auth-me'))
    assert response.status_code == 401

@pytest.mark.django_db
def test_patch_me_updates_display_name(api_client, generate_jwt):
    User.objects.create(email='test@example.com', display_name='Old Name')
    token = generate_jwt()
    response = api_client.patch(
        reverse('auth-me'),
        {'display_name': 'New Name'},
        format='json',
        HTTP_AUTHORIZATION=f'Bearer {token}'
    )
    assert response.status_code == 200
    assert response.data['display_name'] == 'New Name'
    user = User.objects.first()
    assert user.display_name == 'New Name'
