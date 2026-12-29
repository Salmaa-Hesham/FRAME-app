import os

os.environ["TESTING"] = "1"
os.environ["DJANGO_DEBUG"] = "1"
os.environ.setdefault("DJANGO_SECRET_KEY", "test-only-000000000000000000000000000000000000000000000000")
os.environ.setdefault("USE_SQLITE", "0" if os.environ.get("DATABASE_URL") else "1")
os.environ["REDIS_URL"] = ""
os.environ["CELERY_TASK_ALWAYS_EAGER"] = "1"
from .settings import *  # noqa: F403, E402

ALLOWED_HOSTS = ["testserver", "localhost"]
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
