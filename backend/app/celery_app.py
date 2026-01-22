import os
from celery import Celery
from .config import settings

# Default to eager mode (no Redis needed) for simple local demo
# Set CELERY_EAGER=false to use Redis broker/backend
CELERY_EAGER = os.getenv("CELERY_EAGER", "true").lower() == "true"

celery_app = Celery("sde_queue")

if CELERY_EAGER:
    # In-memory broker/backend for simple demo
    celery_app.conf.broker_url = "memory://"
    celery_app.conf.result_backend = "cache+memory://"
    celery_app.conf.task_always_eager = True
    celery_app.conf.task_eager_propagates = True
else:
    celery_app.conf.broker_url = settings.BROKER_URL
    celery_app.conf.result_backend = settings.RESULT_BACKEND

celery_app.conf.update(
    task_acks_late=settings.CELERY_TASK_ACKS_LATE,
    worker_prefetch_multiplier=settings.CELERY_TASK_PREFETCH_MULTIPLIER,
    task_time_limit=settings.CELERY_TASK_TIME_LIMIT,
    task_soft_time_limit=settings.CELERY_TASK_SOFT_TIME_LIMIT,
    task_routes={
        "app.tasks.send_email": {"queue": "emails"},
        "app.tasks.process_image": {"queue": "images"},
        "app.tasks.data_crunch": {"queue": "data"},
    },
    beat_schedule={
        # Simple periodic example: run data crunch every minute
        "data-crunch-every-minute": {
            "task": "app.tasks.data_crunch",
            "schedule": 60.0,
            "args": ("beat", {"source": "scheduled"}),
        },
    },
)

# Auto-discover tasks in app.tasks
celery_app.autodiscover_tasks(packages=["app"])  # looks for tasks.py in app
