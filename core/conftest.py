import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from core.users.models import UserRole

User = get_user_model()


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def system_admin_user() -> User:
    return User.objects.create(mobile="+989998887766", role=UserRole.SYSTEM_ADMIN)
