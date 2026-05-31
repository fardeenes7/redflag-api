import logging
from django.conf import settings
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
import jwt
from .models import User

logger = logging.getLogger(__name__)

class NextAuthJWTAuthentication(BaseAuthentication):
    def authenticate(self, request):
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return None

        if not auth_header.startswith('Bearer '):
            return None

        token = auth_header.split(' ')[1]
        
        try:
            payload = jwt.decode(
                token,
                settings.NEXTAUTH_SECRET,
                algorithms=['HS256']
            )
        except jwt.ExpiredSignatureError:
            logger.warning("Expired JWT token.")
            raise AuthenticationFailed('Token has expired.')
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid JWT token: {e}")
            raise AuthenticationFailed('Invalid token.')

        email = payload.get('email')
        if not email:
            raise AuthenticationFailed('Token missing email claim.')

        display_name = payload.get('name', '')
        avatar_url = payload.get('picture', '')

        user, created = User.objects.get_or_create(
            email=email,
            defaults={
                'display_name': display_name,
                'avatar_url': avatar_url,
                'role': 'user'
            }
        )

        if not created:
            updated = False
            if user.display_name != display_name and display_name:
                user.display_name = display_name
                updated = True
            if user.avatar_url != avatar_url and avatar_url:
                user.avatar_url = avatar_url
                updated = True
            if updated:
                user.save(update_fields=['display_name', 'avatar_url', 'updated_at'])

        return (user, payload)
