import uuid
from unittest.mock import patch
import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from rest_framework.test import APIClient
from stream.models import DailyTitleStat, PlaybackEvent, Profile, Title, WatchlistEntry, WatchProgress
from stream.tasks import process_event

pytestmark = pytest.mark.django_db


def test_public_catalog_is_paginated_and_searchable(catalog):
    client = APIClient()
    response = client.get("/api/v1/catalog/?q=frontier&page_size=2")
    assert response.status_code == 200
    assert response.data["count"] == 1
    assert response.data["results"][0]["slug"] == catalog.slug
    assert all("media_path" not in video for video in response.data["results"][0]["videos"])


def test_catalog_filters_and_hidden_titles(catalog):
    catalog.published = False
    catalog.save()
    response = APIClient().get("/api/v1/catalog/?kind=movie&genre=nature")
    assert response.status_code == 200
    assert response.data["count"] > 0
    assert all(item["kind"] == "movie" for item in response.data["results"])
    assert APIClient().get(f"/api/v1/catalog/{catalog.slug}/").status_code == 404
    assert APIClient().get("/api/v1/catalog/?kind=wrong").status_code == 400


def test_registration_requires_csrf_and_rotates_session():
    client = APIClient(enforce_csrf_checks=True)
    data = {"username": "NewViewer", "password": "Stronger-Test-Password-928!"}
    assert client.post("/api/v1/auth/register/", data, format="json").status_code == 403
    initial = client.get("/api/v1/auth/session/")
    assert initial.data["authenticated"] is False
    csrf = initial.data["csrf_token"]
    response = client.post("/api/v1/auth/register/", data, format="json", HTTP_X_CSRFTOKEN=csrf)
    assert response.status_code == 201
    assert response.data["username"] == "newviewer"
    assert len(response.data["profiles"]) == 1
    assert client.cookies["sessionid"]["httponly"]
    assert client.get("/api/v1/auth/session/").data["authenticated"] is True


def test_login_logout_and_wrong_password(user, profile):
    client = APIClient(enforce_csrf_checks=True)
    token = client.get("/api/v1/auth/session/").data["csrf_token"]
    assert (
        client.post("/api/v1/auth/login/", {"username": "viewer", "password": "wrong"}, format="json", HTTP_X_CSRFTOKEN=token).status_code
        == 400
    )
    response = client.post(
        "/api/v1/auth/login/", {"username": "viewer", "password": "A-real-test-pass-928!"}, format="json", HTTP_X_CSRFTOKEN=token
    )
    assert response.status_code == 200
    assert client.post("/api/v1/auth/logout/", {}, format="json").status_code == 403
    assert client.post("/api/v1/auth/logout/", {}, format="json", HTTP_X_CSRFTOKEN=response.data["csrf_token"]).status_code == 200
    assert client.get("/api/v1/auth/session/").data["authenticated"] is False


def test_weak_password_and_duplicate_username_rejected(user):
    client = APIClient()
    assert client.post("/api/v1/auth/register/", {"username": "someone", "password": "123"}, format="json").status_code == 400
    assert (
        client.post("/api/v1/auth/register/", {"username": "VIEWER", "password": "Something-Strong-928!"}, format="json").status_code == 400
    )


def test_new_catalog_order_and_private_cache_headers(catalog):
    response = APIClient().get("/api/v1/catalog/?sort=new")
    years = [title["year"] for title in response.data["results"]]
    assert years == sorted(years, reverse=True)
    assert response["Cache-Control"] == "private, no-store"
    assert "X-Profile-ID" in response["Vary"]


def test_unauthenticated_writes_are_rejected(catalog):
    assert APIClient().put(f"/api/v1/watchlist/{catalog.slug}/", {}, format="json").status_code == 403
    assert APIClient().get(f"/api/v1/videos/{catalog.videos.first().id}/play/").status_code == 403


def test_profile_limit_and_last_profile(client, profile):
    assert client.delete(f"/api/v1/profiles/{profile.id}/").status_code == 400
    for index in range(4):
        assert client.post("/api/v1/profiles/", {"name": f"Profile {index}"}, format="json").status_code == 201
    assert client.post("/api/v1/profiles/", {"name": "One too many"}, format="json").status_code == 400


def test_profiles_cannot_be_accessed_by_another_account(client, catalog):
    other = get_user_model().objects.create_user(username="other")
    foreign = Profile.objects.create(user=other, name="Private")
    assert client.patch(f"/api/v1/profiles/{foreign.id}/", {"name": "Changed"}, format="json").status_code == 404
    assert client.delete(f"/api/v1/profiles/{foreign.id}/").status_code == 404
    client.credentials(HTTP_X_PROFILE_ID=str(foreign.id))
    assert client.get("/api/v1/home/").status_code == 404
    assert client.get("/api/v1/watchlist/").status_code == 404


def test_kids_profile_filters_every_catalog_path(client, profile, catalog):
    profile.is_kids = True
    profile.save()
    mature = Title.objects.get(slug="after-hours")
    response = client.get("/api/v1/catalog/")
    assert all(item["maturity"] <= 12 for item in response.data["results"])
    assert client.get(f"/api/v1/catalog/{mature.slug}/").status_code == 404
    assert client.get(f"/api/v1/videos/{mature.videos.first().id}/play/").status_code == 404
    assert client.put(f"/api/v1/watchlist/{mature.slug}/", {}, format="json").status_code == 404
    home = client.get("/api/v1/home/").data
    assert home["featured"]["maturity"] <= 12
    assert all(title["maturity"] <= 12 for rail in home["rails"] for title in rail["titles"])


def test_watchlist_is_idempotent_and_profile_scoped(client, profile, catalog):
    path = f"/api/v1/watchlist/{catalog.slug}/"
    assert client.put(path, {}, format="json").status_code == 201
    assert client.put(path, {}, format="json").status_code == 200
    assert WatchlistEntry.objects.count() == 1
    second = Profile.objects.create(user=profile.user, name="Second")
    client.credentials(HTTP_X_PROFILE_ID=str(second.id))
    assert client.get("/api/v1/watchlist/").data == []
    client.credentials(HTTP_X_PROFILE_ID=str(profile.id))
    assert client.delete(path).status_code == 204
    assert client.delete(path).status_code == 204


def test_progress_validation_resume_and_completion(client, profile, catalog):
    video = catalog.videos.first()
    data = {"video_id": video.id, "position_seconds": 7}
    assert client.post("/api/v1/progress/", data, format="json").status_code == 200
    assert client.get(f"/api/v1/videos/{video.id}/play/").data["position_seconds"] == 7
    home = client.get("/api/v1/home/").data
    assert home["continue_watching"][0]["video_id"] == video.id
    assert client.post("/api/v1/progress/", {**data, "position_seconds": -1}, format="json").status_code == 400
    assert client.post("/api/v1/progress/", {**data, "position_seconds": 1000}, format="json").status_code == 400
    assert client.post("/api/v1/progress/", {**data, "position_seconds": 20}, format="json").data["completed"] is True
    assert client.get(f"/api/v1/videos/{video.id}/play/").data["position_seconds"] == 0
    assert client.get("/api/v1/home/").data["continue_watching"] == []
    assert WatchProgress.objects.count() == 1


def test_progress_does_not_leak_across_profiles(client, profile, catalog):
    video = catalog.videos.first()
    client.post("/api/v1/progress/", {"video_id": video.id, "position_seconds": 8}, format="json")
    second = Profile.objects.create(user=profile.user, name="Second")
    client.credentials(HTTP_X_PROFILE_ID=str(second.id))
    assert client.get("/api/v1/progress/").data == []
    assert client.get(f"/api/v1/videos/{video.id}/play/").data["position_seconds"] == 0


def test_worker_is_idempotent(profile, catalog):
    event = PlaybackEvent.objects.create(profile=profile, video=catalog.videos.first())
    process_event.run(str(event.id))
    process_event.run(str(event.id))
    assert DailyTitleStat.objects.get().plays == 1
    event.refresh_from_db()
    assert event.processed_at is not None


def test_event_api_deduplicates_and_processes(client, catalog, django_capture_on_commit_callbacks):
    data = {"event_id": str(uuid.uuid4()), "video_id": catalog.videos.first().id}
    with django_capture_on_commit_callbacks(execute=True):
        assert client.post("/api/v1/events/", data, format="json").status_code == 202
    assert client.post("/api/v1/events/", data, format="json").status_code == 202
    assert PlaybackEvent.objects.count() == 1
    assert DailyTitleStat.objects.get().plays == 1


def test_broker_outage_retains_event_for_recovery(client, catalog, django_capture_on_commit_callbacks):
    with patch("stream.tasks.process_event.delay", side_effect=ConnectionError("broker down")):
        with django_capture_on_commit_callbacks(execute=True):
            response = client.post("/api/v1/events/", {"event_id": str(uuid.uuid4()), "video_id": catalog.videos.first().id}, format="json")
    assert response.status_code == 202
    event = PlaybackEvent.objects.get()
    assert event.processed_at is None
    process_event.run(str(event.id))
    assert DailyTitleStat.objects.get().plays == 1


def test_seed_is_repeatable_and_preserves_user_state(client, catalog):
    client.put(f"/api/v1/watchlist/{catalog.slug}/", {}, format="json")
    call_command("seed_catalog", verbosity=0)
    assert Title.objects.count() == 14
    assert WatchlistEntry.objects.count() == 1


def test_health_readiness_and_request_ids(client):
    assert client.get("/healthz/").status_code == 200
    response = client.get("/readyz/")
    assert response.status_code == 200
    assert response.json()["checks"]["database"]
    assert uuid.UUID(response["X-Request-ID"])
    with patch("stream.health.connection.cursor", side_effect=RuntimeError("database down")):
        assert client.get("/readyz/").status_code == 503
