# Simple Distributed Task Queue & Scheduler

A minimal, production-minded background job system using FastAPI + Celery + Redis with a small React UI. Keeps things simple while demonstrating reliability, scheduling, monitoring, and horizontal worker processing.

## Architecture
- API (FastAPI): accepts tasks, serves the React UI.
- Broker/Result (Redis): reliable at-least-once delivery; stores task results.
- Worker Pool (Celery workers): concurrent processors for email, image, and data jobs.
- Scheduler (Celery Beat): periodic tasks (cron-like) and delayed/ETA tasks.
- Monitoring (Flower): dashboard for queues, tasks, and worker health.

Data flow: Client → Enqueue API → Broker queue → Worker executes → Result backend; status/result queried via API.

## Quick Start (Docker Desktop on Windows)
1. Start services:
```powershell
cd "d:\Jitendra\ML Projects\SDE Message queue"
docker compose up --build
```
2. Open the UI: http://localhost:8000/
3. Enqueue tasks from the UI and view status.
4. Monitoring: http://localhost:5555 (Flower)

Stop with `docker compose down`.

## API
- POST `/enqueue` { task_name, payload, delay_seconds? }
- GET `/status/{task_id}` → { state, info }
- GET `/result/{task_id}` → final payload or pending state

Supported `task_name`:
- `send_email`: payload `{ recipient, subject, body }`
- `process_image`: payload `{ image_url, operation: thumbnail|grayscale|rotate }`
- `data_crunch`: payload `{ dataset, options? }`

Use `delay_seconds` for simple delayed jobs; Celery Beat runs `data_crunch` every minute as a demo.

## Reliability Notes
- At-least-once delivery: tasks should be idempotent-friendly; payload hash used as a stable key.
- Acks-late: tasks are acknowledged after execution to reduce loss on worker crashes.
- Retries: exponential backoff for transient errors; non-retryable errors return structured failures.
- Back-pressure: `worker_prefetch_multiplier=1` to avoid build-up on a single worker.
- Priority/Queues: routes separate queues (`emails`, `images`, `data`).

## Testing (Local, eager mode)
Run Python tests without Docker:
```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r backend\requirements.txt
pytest -q
```

## Common Interview Talking Points
- Worker crash: late ack + retries; result backend ensures status observability.
- Scaling: run more `worker` replicas; Redis scales with clustering/sentinel; partition queues if needed.
- Ordering/priority: separate queues or use priority routing; avoid thundering herd via sensible prefetch.
- Scheduling: Celery Beat for recurring; `countdown`/`eta` for delayed; DAGs would require higher-level orchestrators (e.g., Airflow).
- Monitoring: Flower + logs; detect stuck tasks via `time_limit`/`soft_time_limit`.
- Security: protect enqueue API with auth (omitted here to keep demo simple).

## File Structure
- `backend/app`: FastAPI, Celery config and tasks, static React UI.
- `docker-compose.yml`: orchestrates Redis, API, worker, beat, Flower.
- `tests/`: pytest for task logic.

## Simulations
- Trigger retries: send email subject starting with `fail`.
- Invalid operation: `process_image` with `operation=invalid` returns a failure.

## Next Ideas (Optional)
- Add auth and rate limits on `/enqueue`.
- Persist metadata in Postgres (SQLModel) for richer dashboards.
- Auto-scaling: K8s HPA based on queue depth.
