"""Bootstrap the first account on an empty Render database only."""
import os

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import transaction


def bootstrap_admin():
    User = get_user_model()
    if not settings.ON_RENDER or User.objects.exists():
        return
    password = os.environ.get('INITIAL_ADMIN_PASSWORD')
    if not password:
        raise RuntimeError('Set INITIAL_ADMIN_PASSWORD for the first deployment.')
    validate_password(password, User(username='admin'))
    with transaction.atomic():
        User.objects.create_superuser(username='admin', password=password)


bootstrap_admin()
