from django.contrib import admin
from .models import DailyTitleStat, Genre, PlaybackEvent, Profile, Title, Video, WatchlistEntry, WatchProgress


class VideoInline(admin.TabularInline):
    model = Video
    extra = 0


@admin.register(Title)
class TitleAdmin(admin.ModelAdmin):
    list_display = ["name", "kind", "year", "maturity", "featured", "published", "trending_rank"]
    list_filter = ["kind", "published", "featured", "genres"]
    search_fields = ["name", "synopsis"]
    prepopulated_fields = {"slug": ("name",)}
    filter_horizontal = ["genres"]
    inlines = [VideoInline]


@admin.register(PlaybackEvent, DailyTitleStat)
class AnalyticsAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


admin.site.register([Genre, Profile, Video, WatchlistEntry, WatchProgress])
