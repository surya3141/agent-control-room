"""
Celery application configuration for async task processing.
"""

from celery import Celery
from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "agent_control_room",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.conf.update(
    # Serialization
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    
    # Timezone
    timezone="UTC",
    enable_utc=True,
    
    # Task settings
    task_track_started=True,
    task_time_limit=600,  # 10 min hard limit
    task_soft_time_limit=540,  # 9 min soft limit
    
    # Result settings
    result_expires=86400,  # 24 hours
    
    # Worker settings
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
    worker_concurrency=4,
    
    # Retry settings
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    
    # Beat schedule for periodic tasks
    beat_schedule={
        "aggregate-cost-analytics-hourly": {
            "task": "app.celery_app.tasks.aggregate_cost_analytics",
            "schedule": 3600.0,  # Every hour
            "args": ("hourly",),
        },
        "cleanup-old-notifications": {
            "task": "app.celery_app.tasks.cleanup_old_notifications",
            "schedule": 86400.0,  # Daily
        },
        "run-quality-checks-on-recent": {
            "task": "app.celery_app.tasks.batch_quality_check",
            "schedule": 1800.0,  # Every 30 minutes
        },
    },
)

# Auto-discover tasks
celery_app.autodiscover_tasks(["app.celery_app"])
