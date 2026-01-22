import time
import hashlib
from typing import Dict, Any
from celery import shared_task

# Simple idempotency helper: derive a stable key from payload

def _make_idempotency_key(task_name: str, payload: Dict[str, Any]) -> str:
    s = f"{task_name}:{sorted(payload.items())}"
    return hashlib.sha256(s.encode()).hexdigest()


# ==================== Plain functions for eager mode ====================

def send_email_sync(recipient: str, subject: str, body: str, idempotency_key: str | None = None) -> Dict[str, Any]:
    payload = {"recipient": recipient, "subject": subject, "body": body}
    key = idempotency_key or _make_idempotency_key("send_email", payload)
    time.sleep(1)
    # In eager mode, simulate success after "retries" (just succeed)
    return {"status": "sent", "idempotency_key": key, "to": recipient, "subject": subject}


def process_image_sync(image_url: str, operation: str = "thumbnail", idempotency_key: str | None = None) -> Dict[str, Any]:
    payload = {"image_url": image_url, "operation": operation}
    key = idempotency_key or _make_idempotency_key("process_image", payload)
    time.sleep(1)
    if operation not in {"thumbnail", "grayscale", "rotate"}:
        return {"status": "failed", "error": "invalid-operation", "operation": operation}
    return {"status": "ok", "idempotency_key": key, "operation": operation, "image_url": image_url}


def data_crunch_sync(dataset: str, options: Dict[str, Any] | None = None, idempotency_key: str | None = None) -> Dict[str, Any]:
    options = options or {}
    payload = {"dataset": dataset, "options": options}
    key = idempotency_key or _make_idempotency_key("data_crunch", payload)
    time.sleep(1)
    result = {"rows": 42, "summary": {"mean": 3.14, "std": 1.23}}
    return {"status": "ok", "idempotency_key": key, "dataset": dataset, "result": result}


# ==================== Celery tasks (for full mode with broker) ====================

@shared_task(bind=True, autoretry_for=(RuntimeError,), retry_backoff=2, retry_kwargs={"max_retries": 3})
def send_email(self, recipient: str, subject: str, body: str, idempotency_key: str | None = None) -> Dict[str, Any]:
    # Simulate email sending (idempotent-friendly)
    payload = {"recipient": recipient, "subject": subject, "body": body}
    key = idempotency_key or _make_idempotency_key("send_email", payload)

    # Simulate processing time
    time.sleep(1)

    # Fake transient failure example
    if subject.lower().startswith("fail") and self.request.retries < self.max_retries:
        raise RuntimeError("Transient email service error")

    return {"status": "sent", "idempotency_key": key, "to": recipient, "subject": subject}


@shared_task(bind=True, autoretry_for=(RuntimeError,), retry_backoff=True, retry_kwargs={"max_retries": 3})
def process_image(self, image_url: str, operation: str = "thumbnail", idempotency_key: str | None = None) -> Dict[str, Any]:
    payload = {"image_url": image_url, "operation": operation}
    key = idempotency_key or _make_idempotency_key("process_image", payload)
    time.sleep(2)
    if operation not in {"thumbnail", "grayscale", "rotate"}:
        # Non-retryable error
        return {"status": "failed", "error": "invalid-operation", "operation": operation}
    return {"status": "ok", "idempotency_key": key, "operation": operation, "image_url": image_url}


@shared_task(bind=True, autoretry_for=(RuntimeError,), retry_backoff=True, retry_kwargs={"max_retries": 2})
def data_crunch(self, dataset: str, options: Dict[str, Any] | None = None, idempotency_key: str | None = None) -> Dict[str, Any]:
    options = options or {}
    payload = {"dataset": dataset, "options": options}
    key = idempotency_key or _make_idempotency_key("data_crunch", payload)
    time.sleep(1)
    # Simulate compute
    result = {"rows": 42, "summary": {"mean": 3.14, "std": 1.23}}
    return {"status": "ok", "idempotency_key": key, "dataset": dataset, "result": result}
