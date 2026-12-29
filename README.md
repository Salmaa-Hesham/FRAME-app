# FRAME

A working streaming application for DevOps practice. Vue 3 + TypeScript serves a cinematic catalog; Django REST Framework owns accounts, profiles, saved lists, viewing progress, and playback metadata. PostgreSQL stores application state, Redis brokers background jobs, and Celery processes durable viewing events.

The code is a production-shaped learning foundation. Its service boundaries, database-backed features, migrations, tests, logs, and containers give you something concrete to operate and scale. It has not been load-tested or deployed at Netflix scale.

Track your courses and project milestones in the [DevOps learning checklist](DEVOPS_ROADMAP.md). For clickable checkboxes with saved browser progress, open the [interactive roadmap](http://127.0.0.1:5174/roadmap.html) while the frontend is running, or open [the standalone HTML file](frontend/public/roadmap.html) in your browser. Export and import progress to move between browsers or addresses. After changing the Markdown tasks, run `python scripts/sync_roadmap.py` to refresh the HTML version.

## What works

- Browse 14 fictional films and series, search by title or genre, filter categories, and paginate results.
- Register, sign in, sign out, and restore authenticated sessions through HttpOnly cookies and CSRF-protected requests.
- Create and edit up to five profiles. Kids profiles filter out titles rated above 12 on the server.
- Add and remove titles from a profile's saved list.
- Choose a film or episode and play an original silent 20-second sample video.
- Save playback position, resume an unfinished video, continue to the next episode, and mark completed playback.
- Record deduplicated playback events and aggregate daily title counts in a worker.
- Manage catalog titles, episodes, genres, and analytics through Django Admin.

All titles are fictional. Every title and episode uses the same short sample clip. Profile maturity filtering is implemented; parental PIN protection, subscriptions, licensed content delivery, transcoding, adaptive bitrate streaming, DRM, and billing are outside this version.

## Project layout

    streaming-platform/
      frontend/             Vue application, player, local artwork/media, Nginx image
      backend/
        config/             Django settings, URLs, WSGI, Celery configuration
        stream/             Models, migrations, API, tasks, admin, seed command
        tests/              Auth, CSRF, isolation, playback, worker, health tests
      scripts/              Local setup and reproducible silent video generator
      docs/                 Architecture and API notes
      .github/workflows/    API checks against PostgreSQL and frontend checks
      compose.yaml          Local multi-service environment
      .env.example          Documented development configuration

Earlier projects in the parent folder are preserved. Treat this directory as the repository root if you want its GitHub Actions workflow to run; GitHub discovers workflows only in the repository root's .github/workflows directory.

## Run the full container stack

Install Docker with Compose v2. Run these commands from this directory.

On Windows, generate the local environment file with PowerShell:

    ./scripts/init-env.ps1

If .env already exists, keep it. The file generated during this coding session supports the local preview; Compose explicitly selects PostgreSQL and Redis regardless of its USE_SQLITE value.

On another operating system, copy .env.example to .env and replace DJANGO_SECRET_KEY and the local database password with generated values. Use a URL-safe database password because Compose puts it into DATABASE_URL.

Build and start the services:

    docker compose up --build -d
    docker compose exec api python manage.py seed_catalog

Open http://localhost:8080 and create an account. No shared demo login or administrator password is installed.

To manage content:

    docker compose exec api python manage.py createsuperuser

Then open http://localhost:8080/admin/.

Useful commands:

    docker compose ps
    docker compose logs -f api worker beat
    docker compose exec api python manage.py check
    docker compose stop

The automated test suite uses pytest, as described below. The migration job runs once before API and worker startup. Catalog seeding is explicit so ordinary restarts do not overwrite catalog edits. Re-running seed_catalog updates the fictional catalog metadata while preserving user state.

PostgreSQL and Redis have named volumes and are not published to host ports. The frontend listens only on 127.0.0.1:8080 by default. This Compose environment is for local practice; DEBUG is enabled in the example configuration.

## Local development

Requirements: Python 3.12+ and Node.js 22.12+ (Node 24 is used by the container and CI).

For a quick local preview on Windows, with SQLite and synchronous background tasks:

    ./scripts/setup.ps1 -SQLite

This mode is explicit and restricted to development or testing. It exercises the real Django API and persistence, but it does not exercise PostgreSQL, Redis, Celery transport, or distributed workers.

After setup, start both preview servers from Windows PowerShell with:

    ./scripts/start-preview.ps1

The launcher starts Django on port 8001 and Vite on port 5174 in hidden background processes, waits for the pages to respond, and saves their output in `logs/*.log`. Running it again reuses responsive servers. It uses the existing `.env` and database without changing them. The servers stop when their processes end or Windows restarts; the launcher does not install a startup service. Both FRAME and the interactive roadmap need the frontend server running. You can also open `frontend/public/roadmap.html` directly in a browser while the servers are stopped; use progress export/import when switching between that file address and the preview address.

Alternatively, start the API in one terminal:

    ./.venv/Scripts/python.exe backend/manage.py runserver 127.0.0.1:8001

Start the frontend in another:

    npm --prefix frontend run dev

Open http://127.0.0.1:5174. Vite proxies API and admin traffic to Django; authentication remains same-origin.

On macOS/Linux, create a virtual environment, install backend/requirements-dev.txt, set the variables in .env, run migrate and seed_catalog, and use .venv/bin/python in place of the Windows Python path.

For local PostgreSQL/Redis development, provision those services yourself, set USE_SQLITE=0, CELERY_TASK_ALWAYS_EAGER=0, DATABASE_URL, and REDIS_URL in .env, then run the API, frontend, Celery worker, and a single beat scheduler. Change environment variables before starting any processes.

## Checks

From this directory:

    ./.venv/Scripts/python.exe -m pytest
    ./.venv/Scripts/python.exe -m ruff check backend scripts/generate_sample.py
    ./.venv/Scripts/python.exe backend/manage.py makemigrations --check --dry-run
    npm --prefix frontend test
    npm --prefix frontend run format:check
    npm --prefix frontend run build

The GitHub Actions API job uses a real PostgreSQL 17 service. Tests default to SQLite when no DATABASE_URL is present in the test environment. To run the suite against your PostgreSQL instance, export DATABASE_URL and USE_SQLITE=0 before invoking pytest; the database user must be allowed to create the test database.

Runtime Python dependencies are pinned in backend/requirements.txt; direct dependencies are recorded in backend/requirements.in. Frontend dependencies are pinned with package-lock.json.

## Operating the application

- GET /healthz/ is a liveness check; GET /readyz/ checks the database and configured Redis connection.
- API responses include X-Request-ID. Application request logs are JSON with method, route template, status, duration, and the same request ID. Credentials and request bodies are not logged.
- Personalized API responses are private and non-cacheable, and vary by Cookie and X-Profile-ID.
- Django sessions live in the database, so API replicas do not require sticky sessions.
- A playback event is committed to PostgreSQL before queue submission. If publication fails, it remains pending. Beat scans every 30 seconds and re-enqueues pending events after the queue recovers.
- Workers lock each event and update its daily counter in one transaction. A duplicate job does not double-count a processed event.
- The API, worker, and scheduler use the same backend image with different commands. Run a single beat scheduler.
- The default production settings require an explicit random secret, explicit hosts, secure cookies, and HTTPS redirects. The local example enables DEBUG for plain HTTP on loopback. Configure TLS termination, trusted proxy headers, CSRF origins, and secret storage before an internet deployment.
- Maturity filtering is a profile preference within one account, not a separate authorization boundary between family members. Every profile is owned by the authenticated account; another account's profile ID is rejected.
- Progress uses last-write-wins semantics. Simultaneous viewing of the same episode from multiple devices is not reconciled.
- Media URLs currently point to a public bundled sample. The metadata endpoint requires authentication, but public sample bytes are intentionally not an entitlement or DRM implementation.
- Playback event counts are analytics, not a billing-grade measure of completed views. Event IDs are client-supplied; data retention and abuse controls need their own design.

See [architecture](docs/ARCHITECTURE.md), [API notes](docs/API.md), [application and web server study notes](docs/APPLICATIONS_AND_WEB_SERVERS.md), the [three-node Stage 1 lab](labs/stage1/README.md), and [asset credits](frontend/public/ASSETS.md).

## Verification performed in this workspace

Backend tests and lint, frontend tests, TypeScript, and the production frontend build were run locally. Browser checks use the local SQLite/eager-task preview. Docker is not installed in this workspace, so the Compose stack, PostgreSQL execution, and real Redis/Celery transport still need to be run in an environment with Docker. CI is configured for PostgreSQL, but has not been submitted to an external repository.

## Regenerate the sample footage

The checked-in file works without generation tools. To reproduce it, use a Python environment with scripts/requirements-media.txt installed, remove the existing sample file intentionally, and run:

    python scripts/generate_sample.py

The generator creates silent original visuals; it does not download or generate audio. Catalog sample durations are 20 seconds.

