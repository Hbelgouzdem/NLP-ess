"""Entrée Celery et reprise périodique des jobs en attente."""

from celery import Celery

from app.core.config import settings

celery = Celery("docuflow", broker=settings().redis_url, include=["app.workers.tasks"])
celery.conf.update(
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    broker_transport_options={"visibility_timeout": 21600},
    broker_connection_retry_on_startup=True,
    task_publish_retry=False,
    broker_connection_timeout=3,
    task_ignore_result=True,
    beat_schedule={"recover-pending": {"task": "docuflow.recover", "schedule": 45.0}},
)
