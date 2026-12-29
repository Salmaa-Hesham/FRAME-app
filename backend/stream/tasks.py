import logging
from celery import shared_task
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from .models import DailyTitleStat, PlaybackEvent

logger = logging.getLogger(__name__)


def enqueue_event(event_id):
    try:
        process_event.delay(event_id)
    except Exception:
        # The durable row remains pending. Beat re-enqueues it after the broker recovers.
        logger.exception("Queue unavailable; playback event retained for recovery")


@shared_task(autoretry_for=(Exception,), retry_backoff=True, max_retries=5)
def process_event(event_id):
    with transaction.atomic():
        event = PlaybackEvent.objects.select_for_update().select_related("video").filter(pk=event_id).first()
        if event is None or event.processed_at is not None:
            return
        stat, _ = DailyTitleStat.objects.get_or_create(title_id=event.video.title_id, date=event.created_at.date())
        DailyTitleStat.objects.filter(pk=stat.pk).update(plays=F("plays") + 1)
        event.processed_at = timezone.now()
        event.save(update_fields=["processed_at"])


@shared_task
def drain_events():
    ids = list(PlaybackEvent.objects.filter(processed_at__isnull=True).order_by("created_at").values_list("id", flat=True)[:500])
    for event_id in ids:
        process_event.delay(str(event_id))
    return len(ids)
