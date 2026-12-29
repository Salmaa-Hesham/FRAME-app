from django.conf import settings
from django.db import connection
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from redis import Redis
from redis.exceptions import RedisError


@require_GET
def live(request):
    return JsonResponse({"status": "ok", "service": "frame-api"})


@require_GET
def ready(request):
    checks = {}
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            checks["database"] = cursor.fetchone()[0] == 1
    except Exception:
        checks["database"] = False
    if settings.REDIS_URL:
        try:
            checks["redis"] = bool(Redis.from_url(settings.REDIS_URL, socket_connect_timeout=1, socket_timeout=1).ping())
        except RedisError:
            checks["redis"] = False
    healthy = all(checks.values())
    return JsonResponse({"status": "ready" if healthy else "unavailable", "checks": checks}, status=200 if healthy else 503)
