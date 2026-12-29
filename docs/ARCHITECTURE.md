# Application architecture

FRAME is a modular Django application with separate frontend, API, queue, worker, scheduler, and database processes. These are deployable boundaries for infrastructure practice, without adding network hops between every domain model.

~~~mermaid
flowchart LR
    Browser --> Web["Vue static files / Nginx"]
    Web --> API["Django REST API"]
    Web --> Media["Public sample video"]
    API --> PG[("PostgreSQL")]
    API --> Redis[("Redis")]
    Redis --> Worker["Celery worker"]
    Worker --> PG
    Beat["Single Celery beat scheduler"] --> Redis
~~~

## Boundaries

| Process | Responsibility | Persistent state |
| --- | --- | --- |
| Frontend | Navigation, catalog UI, profile selection, native video player | Selected-profile preference in sessionStorage |
| API | Sessions, authorization, catalog queries, watchlist, progress, event acceptance | PostgreSQL |
| Worker | Idempotent daily playback aggregation | PostgreSQL |
| Beat | Re-enqueue pending events every 30 seconds | Small scheduler state; events remain in PostgreSQL |
| Redis | Celery transport and advisory API throttle cache | Redis AOF volume |
| PostgreSQL | Accounts, sessions, profiles, catalog, progress, events, counters | PostgreSQL data volume |
| Migration job | Apply schema before services start | Django migration table |

## Data model

- Django User -> Profile (at most five profiles per account).
- Title <-> Genre.
- Title -> Video (episode zero for a film; positive episode numbers for a series).
- Profile + Title -> unique WatchlistEntry.
- Profile + Video -> unique WatchProgress.
- PlaybackEvent UUID -> Profile + Video; processing timestamp is the idempotency marker.
- Title + UTC date -> unique DailyTitleStat.

Ownership comes from the session, never from a body-supplied user ID. An optional X-Profile-ID header must belong to that session's account. Published/maturity filtering is shared by catalog, details, watchlist, progress, and playback endpoints.

## Event acceptance and recovery

1. The player generates a UUID for a play and sends it to the API.
2. The API validates the session, profile, and video.
3. The API inserts a durable event row. Reusing the same UUID with the same profile/video is accepted without creating another row.
4. After commit, it attempts to publish a Celery task. Queue publication has bounded connection timeouts and no in-request publish retries.
5. A worker locks the event, increments its date/title counter, and marks it processed within a single database transaction.
6. Beat periodically re-enqueues still-pending rows. Duplicate tasks are harmless once the event is processed.

This is an at-least-once delivery design with an idempotent consumer. The durable inbox closes the gap between committing an event and publishing a message; it does not make the database and Redis one atomic transaction.

## Media boundary

The supplied MP4 is an original silent motion study, served as a public static asset with byte ranges. Catalog runtimes describe fictional productions; the player uses the real sample duration for progress. Real protected-content delivery would require a distinct media storage/distribution and entitlement design.

## Failure behavior

| Failure | Behavior |
| --- | --- |
| Database unavailable | API readiness is 503; persistent features cannot operate |
| Redis unavailable | Readiness is 503; throttle-backed login can fail; accepted event rows remain durable if the database write succeeded |
| Queue publication fails | The committed event is retained for the scheduler to retry |
| Worker unavailable | Pending events accumulate and process after workers recover |
| Worker repeats a task | Event lock and processed_at prevent a second aggregate increment |
| Browser closes during playback | A keepalive progress write is attempted; the last successfully acknowledged position is retained |
| Video bytes fail | Player displays an error and retry action |
| Backend request fails | Frontend displays a retryable error; it has no fake catalog fallback |

## Boundaries still to validate

The included containers and PostgreSQL CI job are a starting point. Real traffic capacity, resource limits, connection-pool sizing, HLS delivery, signed URLs, background-job throughput, retention, backup/restore, service observability, deployment rollbacks, and regional resilience have not been established by this application.

