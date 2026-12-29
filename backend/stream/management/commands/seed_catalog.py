from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify
from stream.catalog_data import CATALOG
from stream.models import Genre, Title, Video


class Command(BaseCommand):
    help = "Idempotently seed the fictional catalog. Does not create users or delete user data."

    @transaction.atomic
    def handle(self, *args, **options):
        for rank, row in enumerate(CATALOG, start=1):
            slug, name, kind, year, maturity, runtime, artwork, genres, tagline, synopsis, featured, accent = row
            title, _ = Title.objects.update_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "kind": kind,
                    "year": year,
                    "maturity": maturity,
                    "runtime_minutes": runtime,
                    "artwork": artwork,
                    "tagline": tagline,
                    "synopsis": synopsis,
                    "featured": featured,
                    "trending_rank": rank,
                    "accent": accent,
                    "published": True,
                },
            )
            title.genres.set([Genre.objects.get_or_create(slug=slugify(genre), defaults={"name": genre})[0] for genre in genres])
            episodes = (
                [
                    ("Into the unknown", "Every journey begins with a little curiosity."),
                    ("A different perspective", "Familiar paths lead to unexpected discoveries."),
                    ("The way forward", "The things we find stay with us."),
                ]
                if kind == "series"
                else [(name, synopsis)]
            )
            for number, (episode_name, episode_synopsis) in enumerate(episodes, start=1):
                Video.objects.update_or_create(
                    title=title,
                    season=1,
                    episode=number if kind == "series" else 0,
                    defaults={"name": episode_name, "synopsis": episode_synopsis, "duration_seconds": 20, "media_path": "sample.mp4"},
                )
        self.stdout.write(self.style.SUCCESS(f"Seeded {len(CATALOG)} titles. Every title uses the same original silent preview clip."))
