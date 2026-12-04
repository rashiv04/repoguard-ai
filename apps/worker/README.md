# Scanner worker
The worker runs `repoguard.tasks:celery` from the shared Python application package.
It receives scan IDs only. Cloud AI keys are deliberately absent from this container.
Concurrency is one per worker; scale isolated worker containers instead of in-process concurrency.
