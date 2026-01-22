import os

class Settings:
    REDIS_HOST: str = os.getenv("REDIS_HOST", "redis")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_DB: int = int(os.getenv("REDIS_DB", "0"))
    BROKER_URL: str = os.getenv("BROKER_URL", f"redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}")
    RESULT_BACKEND: str = os.getenv("RESULT_BACKEND", BROKER_URL)

    # Celery reliability tuning (simple defaults)
    CELERY_TASK_PREFETCH_MULTIPLIER: int = int(os.getenv("CELERY_TASK_PREFETCH_MULTIPLIER", "1"))
    CELERY_TASK_ACKS_LATE: bool = os.getenv("CELERY_TASK_ACKS_LATE", "true").lower() == "true"
    CELERY_TASK_TIME_LIMIT: int = int(os.getenv("CELERY_TASK_TIME_LIMIT", "300"))  # seconds
    CELERY_TASK_SOFT_TIME_LIMIT: int = int(os.getenv("CELERY_TASK_SOFT_TIME_LIMIT", "240"))

settings = Settings()
