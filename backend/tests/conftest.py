import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management import call_command
from rest_framework.test import APIClient
from stream.models import Profile, Title


@pytest.fixture(autouse=True)
def clear_throttle_cache():
    cache.clear()


@pytest.fixture
def catalog(db):
    call_command("seed_catalog", verbosity=0)
    return Title.objects.get(slug="the-last-frontier")


@pytest.fixture
def user(db):
    return get_user_model().objects.create_user(username="viewer", password="A-real-test-pass-928!")


@pytest.fixture
def profile(user):
    return Profile.objects.create(user=user, name="Viewer")


@pytest.fixture
def client(profile):
    client = APIClient()
    client.force_authenticate(profile.user)
    client.credentials(HTTP_X_PROFILE_ID=str(profile.id))
    return client
