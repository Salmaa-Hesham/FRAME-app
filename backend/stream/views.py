import logging
from urllib.parse import quote
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import generics, permissions, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Genre, PlaybackEvent, Profile, Title, Video, WatchlistEntry, WatchProgress
from .serializers import (
    GenreSerializer,
    LoginSerializer,
    PlaybackEventSerializer,
    ProfileSerializer,
    ProgressInputSerializer,
    ProgressSerializer,
    RegistrationSerializer,
    TitleSerializer,
)
from .tasks import enqueue_event

logger = logging.getLogger(__name__)


def profile_for(request):
    if hasattr(request, "_frame_profile"):
        return request._frame_profile
    if not request.user.is_authenticated:
        request._frame_profile = None
        return None
    profile_id = request.headers.get("X-Profile-ID")
    profiles = Profile.objects.filter(user=request.user)
    if profile_id:
        try:
            profile_id = int(profile_id)
        except ValueError as exc:
            raise ValidationError({"profile": "Invalid profile ID."}) from exc
        profile = get_object_or_404(profiles, pk=profile_id)
    else:
        profile = profiles.first()
        if profile is None:
            raise ValidationError({"profile": "Create a profile first."})
    request._frame_profile = profile
    return profile


def catalog_for(request):
    queryset = Title.objects.filter(published=True).prefetch_related("genres", "videos")
    profile = profile_for(request)
    return queryset.filter(maturity__lte=12) if profile and profile.is_kids else queryset


def video_for(request, video_id):
    return get_object_or_404(
        Video.objects.select_related("title").filter(title__in=catalog_for(request)),
        pk=video_id,
    )


def session_payload(request):
    return {
        "authenticated": request.user.is_authenticated,
        "username": request.user.username if request.user.is_authenticated else None,
        "profiles": ProfileSerializer(request.user.profiles.all(), many=True).data if request.user.is_authenticated else [],
        "csrf_token": get_token(request),
    }


@method_decorator(ensure_csrf_cookie, name="dispatch")
class SessionView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        response = Response(session_payload(request))
        response["Cache-Control"] = "no-store"
        return response


@method_decorator(csrf_protect, name="dispatch")
class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_scope = "register"

    def post(self, request):
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            with transaction.atomic():
                user = get_user_model().objects.create_user(
                    username=data["username"].lower(),
                    email=data.get("email", ""),
                    password=data["password"],
                )
                Profile.objects.create(user=user, name="My profile")
        except IntegrityError:
            return Response({"error": "That username is already taken."}, status=409)
        login(request, user)
        return Response(session_payload(request), status=201)


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(request, username=serializer.validated_data["username"].lower(), password=serializer.validated_data["password"])
        if user is None:
            return Response({"error": "Username or password is incorrect."}, status=400)
        login(request, user)
        return Response(session_payload(request))


class LogoutView(APIView):
    def post(self, request):
        logout(request)
        return Response({"csrf_token": get_token(request)})


class ProfileListView(APIView):
    def get(self, request):
        return Response(ProfileSerializer(request.user.profiles.all(), many=True).data)

    def post(self, request):
        serializer = ProfileSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            get_user_model().objects.select_for_update().get(pk=request.user.pk)
            if request.user.profiles.count() >= 5:
                raise ValidationError({"profile": "An account can have up to five profiles."})
            serializer.save(user=request.user)
        return Response(serializer.data, status=201)


class ProfileDetailView(APIView):
    def patch(self, request, pk):
        profile = get_object_or_404(Profile, pk=pk, user=request.user)
        serializer = ProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        with transaction.atomic():
            get_user_model().objects.select_for_update().get(pk=request.user.pk)
            profile = get_object_or_404(Profile, pk=pk, user=request.user)
            if request.user.profiles.count() <= 1:
                raise ValidationError({"profile": "Keep at least one profile on your account."})
            profile.delete()
        return Response(status=204)


class GenreListView(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = GenreSerializer
    queryset = Genre.objects.order_by("name")
    pagination_class = None


class CatalogListView(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = TitleSerializer

    def get_queryset(self):
        queryset = catalog_for(self.request)
        query = self.request.query_params.get("q", "").strip()[:100]
        genre = self.request.query_params.get("genre", "")
        kind = self.request.query_params.get("kind", "")
        if query:
            queryset = queryset.filter(Q(name__icontains=query) | Q(synopsis__icontains=query) | Q(genres__name__icontains=query))
        if genre:
            queryset = queryset.filter(genres__slug=genre)
        if kind:
            if kind not in Title.Kind.values:
                raise ValidationError({"kind": "Choose movie or series."})
            queryset = queryset.filter(kind=kind)
        if self.request.query_params.get("sort") == "new":
            queryset = queryset.order_by("-year", "trending_rank", "id")
        return queryset.distinct()


class TitleDetailView(generics.RetrieveAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = TitleSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return catalog_for(self.request)


class HomeView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        titles = catalog_for(request)
        profile = profile_for(request)
        rails = [
            {
                "id": "trending",
                "name": "The conversation starters",
                "subtitle": "Trending on FRAME",
                "titles": TitleSerializer(titles[:10], many=True).data,
            },
            {
                "id": "new",
                "name": "Fresh perspectives",
                "subtitle": "New & noteworthy",
                "titles": TitleSerializer(titles.order_by("-year", "trending_rank")[:8], many=True).data,
            },
            {
                "id": "films",
                "name": "Make a night of it",
                "subtitle": "Films worth staying in for",
                "titles": TitleSerializer(titles.filter(kind="movie")[:8], many=True).data,
            },
            {
                "id": "series",
                "name": "One more episode",
                "subtitle": "Your next obsession",
                "titles": TitleSerializer(titles.filter(kind="series")[:8], many=True).data,
            },
        ]
        continuing = []
        if profile:
            seen = set()
            progress = (
                WatchProgress.objects.filter(
                    profile=profile,
                    completed=False,
                    position_seconds__gt=0,
                    video__title__in=titles,
                )
                .select_related("video__title")
                .prefetch_related("video__title__genres", "video__title__videos")
            )
            for item in progress[:50]:
                if item.video.title_id not in seen:
                    continuing.append(ProgressSerializer(item).data)
                    seen.add(item.video.title_id)
                if len(continuing) == 8:
                    break
            genre_ids = Genre.objects.filter(titles__videos__progress__profile=profile).values_list("id", flat=True).distinct()
            if genre_ids:
                recommended = titles.filter(genres__in=genre_ids).distinct()[:8]
                rails.insert(
                    1,
                    {
                        "id": "for-you",
                        "name": "A little more your world",
                        "subtitle": "Inspired by your viewing genres",
                        "titles": TitleSerializer(recommended, many=True).data,
                    },
                )
        hero = titles.filter(featured=True).first() or titles.first()
        return Response(
            {
                "featured": TitleSerializer(hero).data if hero else None,
                "rails": [rail for rail in rails if rail["titles"]],
                "continue_watching": continuing,
            }
        )


class WatchlistView(APIView):
    def get(self, request):
        titles = catalog_for(request).filter(watchlist_entries__profile=profile_for(request)).order_by("-watchlist_entries__created_at")
        return Response(TitleSerializer(titles, many=True).data)


class WatchlistDetailView(APIView):
    def put(self, request, slug):
        title = get_object_or_404(catalog_for(request), slug=slug)
        _, created = WatchlistEntry.objects.get_or_create(profile=profile_for(request), title=title)
        return Response({"saved": True}, status=201 if created else 200)

    def delete(self, request, slug):
        title = get_object_or_404(catalog_for(request), slug=slug)
        WatchlistEntry.objects.filter(profile=profile_for(request), title=title).delete()
        return Response(status=204)


class ProgressView(APIView):
    def get(self, request):
        progress = (
            WatchProgress.objects.filter(
                profile=profile_for(request),
                video__title__in=catalog_for(request),
            )
            .select_related("video__title")
            .prefetch_related("video__title__genres", "video__title__videos")[:50]
        )
        return Response(ProgressSerializer(progress, many=True).data)

    def post(self, request):
        serializer = ProgressInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        video = video_for(request, serializer.validated_data["video_id"])
        position = serializer.validated_data["position_seconds"]
        if position > video.duration_seconds + 2:
            raise ValidationError({"position_seconds": "Position exceeds this video's duration."})
        position = min(position, video.duration_seconds)
        progress, _ = WatchProgress.objects.update_or_create(
            profile=profile_for(request),
            video=video,
            defaults={"position_seconds": position, "completed": position >= video.duration_seconds * 0.9},
        )
        return Response({"video_id": video.id, "position_seconds": progress.position_seconds, "completed": progress.completed})


class PlaybackView(APIView):
    def get(self, request, pk):
        video = video_for(request, pk)
        progress = WatchProgress.objects.filter(profile=profile_for(request), video=video).first()
        response = Response(
            {
                "video": {"id": video.id, "name": video.name, "episode": video.episode, "season": video.season},
                "title": TitleSerializer(video.title).data,
                "url": settings.MEDIA_BASE_URL + quote(video.media_path, safe="/"),
                "duration_seconds": video.duration_seconds,
                "position_seconds": progress.position_seconds if progress and not progress.completed else 0,
                "sample_notice": "All catalog titles use the same original, silent 20-second motion study.",
            }
        )
        response["Cache-Control"] = "no-store"
        return response


class EventView(APIView):
    throttle_scope = "events"

    def post(self, request):
        serializer = PlaybackEventSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        video = video_for(request, serializer.validated_data["video_id"])
        profile = profile_for(request)
        with transaction.atomic():
            event, created = PlaybackEvent.objects.get_or_create(
                pk=serializer.validated_data["event_id"],
                defaults={"profile": profile, "video": video},
            )
            if event.profile_id != profile.id or event.video_id != video.id:
                raise ValidationError({"event_id": "This event ID has already been used."})
            if created:
                transaction.on_commit(lambda: enqueue_event(str(event.pk)))
        return Response({"accepted": True, "event_id": str(event.pk)}, status=status.HTTP_202_ACCEPTED)
