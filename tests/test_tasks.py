from app.celery_app import celery_app
from app.tasks import send_email, process_image, data_crunch


def setup_module(module=None):
    celery_app.conf.task_always_eager = True


def test_send_email_success():
    res = send_email.delay(recipient="test@example.com", subject="Hello", body="World").get()
    assert res["status"] == "sent"
    assert res["to"] == "test@example.com"


def test_process_image_invalid_operation():
    res = process_image.delay(image_url="http://example.com/a.jpg", operation="invalid").get()
    assert res["status"] == "failed"
    assert res["error"] == "invalid-operation"


def test_data_crunch_output_shape():
    res = data_crunch.delay(dataset="demo").get()
    assert res["status"] == "ok"
    assert "result" in res and "rows" in res["result"]
