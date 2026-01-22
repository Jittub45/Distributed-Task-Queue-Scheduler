from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from celery.result import AsyncResult
from .schemas import EnqueueRequest, EnqueueResponse, TaskStatus
from .tasks import send_email, process_image, data_crunch
from .tasks import send_email_sync, process_image_sync, data_crunch_sync
from .celery_app import celery_app, CELERY_EAGER
import os
import uuid

app = FastAPI(title="Simple Distributed Task Queue")

# Serve static frontend
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(STATIC_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# Task mappings for both modes
TASK_MAP = {
    "send_email": send_email,
    "process_image": process_image,
    "data_crunch": data_crunch,
}

TASK_MAP_SYNC = {
    "send_email": send_email_sync,
    "process_image": process_image_sync,
    "data_crunch": data_crunch_sync,
}

# Simple in-memory store for eager mode results
_eager_results = {}

@app.get("/", include_in_schema=False)
def index():
    index_path = os.path.join(STATIC_DIR, "index.html")
    if not os.path.exists(index_path):
        raise HTTPException(status_code=404, detail="Frontend not found")
    return FileResponse(index_path)

@app.post("/enqueue", response_model=EnqueueResponse)
def enqueue(req: EnqueueRequest):
    if CELERY_EAGER:
        task_fn = TASK_MAP_SYNC.get(req.task_name)
    else:
        task_fn = TASK_MAP.get(req.task_name)
    
    if not task_fn:
        raise HTTPException(status_code=400, detail="Unknown task_name")

    kwargs = req.payload.copy()

    if CELERY_EAGER:
        # Run task synchronously without broker
        task_id = str(uuid.uuid4())
        try:
            result = task_fn(**kwargs)
            _eager_results[task_id] = {"state": "SUCCESS", "result": result}
        except Exception as e:
            _eager_results[task_id] = {"state": "FAILURE", "result": str(e)}
    else:
        if req.delay_seconds:
            async_result = task_fn.apply_async(kwargs=kwargs, countdown=req.delay_seconds)
        else:
            async_result = task_fn.delay(**kwargs)
        task_id = async_result.id

    return EnqueueResponse(
        task_id=task_id,
        status_url=f"/status/{task_id}",
        result_url=f"/result/{task_id}",
    )

@app.get("/status/{task_id}", response_model=TaskStatus)
def status(task_id: str):
    if CELERY_EAGER:
        data = _eager_results.get(task_id, {"state": "PENDING", "result": None})
        return TaskStatus(task_id=task_id, state=data["state"], info=data.get("result"))
    res = AsyncResult(task_id, app=celery_app)
    return TaskStatus(task_id=task_id, state=res.state, info=res.info)

@app.get("/result/{task_id}")
def result(task_id: str):
    if CELERY_EAGER:
        data = _eager_results.get(task_id)
        if not data:
            return {"ready": False, "state": "PENDING"}
        return {"ready": True, "result": data["result"]}
    res = AsyncResult(task_id, app=celery_app)
    if not res.ready():
        return {"ready": False, "state": res.state}
    return {"ready": True, "result": res.get(timeout=1)}
