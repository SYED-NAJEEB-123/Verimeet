"""Background meeting processing worker.

Runs via FastAPI BackgroundTasks for zero-broker local & single-node deployments.
Upgrading to Celery: wrap `process_meeting_pipeline(meeting_id)` in a `@celery_app.task`
backed by Redis/RabbitMQ and invoke `.delay(meeting_id)` from the upload router.
"""
