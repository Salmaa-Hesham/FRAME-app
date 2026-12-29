# FRAME API

Base path: /api/v1/. JSON request and response bodies are used. Same-origin HttpOnly session cookies authenticate requests. Call GET auth/session/ first and send the returned csrf_token as X-CSRFToken on every write, including registration and sign-in. Sign-in rotates the token and returns the new value.

X-Profile-ID selects a profile owned by the current account. If omitted for an authenticated user, the first profile is selected. A foreign profile returns 404. A malformed profile ID returns 400. Passwords are never returned.

| Method | Route | Behavior |
| --- | --- | --- |
| GET | auth/session/ | Session state, account profiles, CSRF token; anonymous allowed |
| POST | auth/register/ | username, password, optional email; creates account, default profile, session |
| POST | auth/login/ | username and password; session and rotated CSRF token |
| POST | auth/logout/ | End the session |
| GET / POST | profiles/ | List owned profiles / create name, color, is_kids |
| PATCH / DELETE | profiles/{id}/ | Edit or delete an owned profile; at least one must remain |
| GET | genres/ | Genre list; anonymous allowed |
| GET | catalog/ | Paginated catalog; q, genre, kind=movie or series, sort=new, page, page_size |
| GET | catalog/{slug}/ | Title and episode metadata; anonymous allowed |
| GET | home/ | Featured title, curated rails, profile-specific continue-watching and genre suggestions |
| GET | watchlist/ | Current profile's visible saved titles |
| PUT / DELETE | watchlist/{slug}/ | Idempotently save or remove a title |
| GET | progress/ | Most recent 50 progress rows for the selected profile |
| POST | progress/ | video_id and position_seconds; validates bounds against server metadata |
| GET | videos/{id}/play/ | Authenticated playback URL, resume position, title, and sample notice |
| POST | events/ | event_id UUID and video_id; durable, deduplicated play event; 202 |
| GET | /healthz/ | Liveness, outside the API base path |
| GET | /readyz/ | Database/Redis readiness, outside the API base path |

Catalog pages default to 24 entries with a maximum of 60. A kids profile receives only titles with maturity <= 12. Only published titles appear. The same policy is applied to related video endpoints.

Successful progress writes return video_id, position_seconds, and completed. Positions within a two-second rounding tolerance are clamped to the server's duration; larger or negative positions are rejected. Completion is at 90% of the actual sample duration. Saving a rewind can clear completion, reflecting a new viewing session.

DRF validation errors have an error object and request_id. CSRF failures from Django can be HTML 403 responses; the frontend handles both JSON and non-JSON errors. All API responses include X-Request-ID and private, no-store cache headers.

Authentication and registration have advisory application-level throttles. A production edge should apply its own traffic policy. There is no subscription or payment API in this version.

## Example request sequence

1. GET /api/v1/auth/session/ and retain the CSRF token and cookies.
2. POST /api/v1/auth/register/ with a username and a strong password, plus X-CSRFToken.
3. Retain the rotated CSRF token and choose one of the returned profile IDs.
4. GET /api/v1/catalog/?kind=series.
5. PUT /api/v1/watchlist/the-last-frontier/ with the session cookie, CSRF header, and profile header.
6. GET /api/v1/videos/{id}/play/ using a video ID returned by the catalog.
7. POST /api/v1/events/ with a fresh UUID when playback starts.
8. POST /api/v1/progress/ periodically and on pause/end.

