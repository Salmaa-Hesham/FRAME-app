from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from .models import Genre, Profile, Title, Video, WatchProgress


class RegistrationSerializer(serializers.Serializer):
    username = serializers.RegexField(r"^[a-zA-Z0-9_.-]+$", min_length=3, max_length=30)
    email = serializers.EmailField(required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, max_length=128, trim_whitespace=False)

    def validate(self, attrs):
        User = get_user_model()
        if User.objects.filter(username__iexact=attrs["username"]).exists():
            raise serializers.ValidationError({"username": "That username is already taken."})
        user = User(username=attrs["username"], email=attrs.get("email", ""))
        try:
            validate_password(attrs["password"], user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)}) from exc
        return attrs


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)


class ProfileSerializer(serializers.ModelSerializer):
    color = serializers.ChoiceField(choices=["#aac6b5", "#c5b1d4", "#e3b294", "#9bbbcf", "#d9cd92"], default="#aac6b5")

    class Meta:
        model = Profile
        fields = ["id", "name", "color", "is_kids"]
        read_only_fields = ["id"]


class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ["name", "slug"]


class VideoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Video
        fields = ["id", "season", "episode", "name", "synopsis", "duration_seconds"]


class TitleSerializer(serializers.ModelSerializer):
    genres = GenreSerializer(many=True, read_only=True)
    videos = VideoSerializer(many=True, read_only=True)

    class Meta:
        model = Title
        fields = [
            "id",
            "slug",
            "name",
            "kind",
            "synopsis",
            "tagline",
            "year",
            "maturity",
            "runtime_minutes",
            "artwork",
            "accent",
            "featured",
            "trending_rank",
            "genres",
            "videos",
        ]


class ProgressInputSerializer(serializers.Serializer):
    video_id = serializers.IntegerField(min_value=1)
    position_seconds = serializers.IntegerField(min_value=0, max_value=86400)


class ProgressSerializer(serializers.ModelSerializer):
    title = TitleSerializer(source="video.title", read_only=True)
    video_id = serializers.IntegerField(read_only=True)
    duration_seconds = serializers.IntegerField(source="video.duration_seconds", read_only=True)

    class Meta:
        model = WatchProgress
        fields = ["video_id", "position_seconds", "completed", "duration_seconds", "updated_at", "title"]


class PlaybackEventSerializer(serializers.Serializer):
    event_id = serializers.UUIDField()
    video_id = serializers.IntegerField(min_value=1)
