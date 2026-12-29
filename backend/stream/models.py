import uuid
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Genre(models.Model):
    name = models.CharField(max_length=40)
    slug = models.SlugField(unique=True)

    def __str__(self):
        return self.name


class Title(models.Model):
    class Kind(models.TextChoices):
        MOVIE = "movie", "Film"
        SERIES = "series", "Series"

    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=150)
    kind = models.CharField(max_length=10, choices=Kind.choices)
    synopsis = models.TextField()
    tagline = models.CharField(max_length=200)
    year = models.PositiveSmallIntegerField(validators=[MinValueValidator(1900), MaxValueValidator(2100)])
    maturity = models.PositiveSmallIntegerField(default=12, validators=[MaxValueValidator(18)])
    runtime_minutes = models.PositiveSmallIntegerField(default=90)
    genres = models.ManyToManyField(Genre, related_name="titles")
    artwork = models.CharField(max_length=100)
    accent = models.CharField(max_length=7, default="#b2b6a9")
    featured = models.BooleanField(default=False)
    trending_rank = models.PositiveSmallIntegerField(default=100)
    published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["trending_rank", "-year", "id"]
        indexes = [
            models.Index(fields=["published", "kind", "trending_rank"]),
            models.Index(fields=["published", "-year"]),
        ]

    def __str__(self):
        return self.name


class Video(models.Model):
    title = models.ForeignKey(Title, on_delete=models.CASCADE, related_name="videos")
    season = models.PositiveSmallIntegerField(default=1)
    episode = models.PositiveSmallIntegerField(default=0)
    name = models.CharField(max_length=150)
    synopsis = models.TextField(blank=True)
    duration_seconds = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    media_path = models.CharField(max_length=200, default="sample.mp4")

    class Meta:
        ordering = ["season", "episode"]
        constraints = [
            models.UniqueConstraint(fields=["title", "season", "episode"], name="unique_title_episode"),
            models.CheckConstraint(condition=models.Q(duration_seconds__gt=0), name="positive_video_duration"),
        ]

    def __str__(self):
        return f"{self.title}: {self.name}"


class Profile(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profiles")
    name = models.CharField(max_length=30)
    color = models.CharField(max_length=7, default="#aac6b5")
    is_kids = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.user.username} / {self.name}"


class WatchlistEntry(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name="watchlist")
    title = models.ForeignKey(Title, on_delete=models.CASCADE, related_name="watchlist_entries")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["profile", "title"], name="unique_profile_watchlist")]


class WatchProgress(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name="progress")
    video = models.ForeignKey(Video, on_delete=models.CASCADE, related_name="progress")
    position_seconds = models.PositiveIntegerField(default=0)
    completed = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [models.UniqueConstraint(fields=["profile", "video"], name="unique_profile_progress")]
        indexes = [models.Index(fields=["profile", "completed", "-updated_at"])]


class PlaybackEvent(models.Model):
    """Durable inbox: written before queue submission, deduplicated by client UUID."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE)
    video = models.ForeignKey(Video, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["processed_at", "created_at"])]


class DailyTitleStat(models.Model):
    title = models.ForeignKey(Title, on_delete=models.CASCADE)
    date = models.DateField()
    plays = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["title", "date"], name="unique_daily_title_stat")]
