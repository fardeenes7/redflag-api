import dj_database_url
from decouple import config

from .base import *

DEBUG = config('DEBUG', default=True, cast=bool)

EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

DATABASES = {
    'default': dj_database_url.config(
        default=config('DATABASE_URL', default='sqlite:///db.sqlite3'),
        conn_max_age=600
    )
}
