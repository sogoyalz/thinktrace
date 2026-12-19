"""Background jobs: a Postgres table (`jobs`) and a worker that takes from it.

A route adds a job in the same transaction as the change that needs it (queue.enqueue), so a
job exists exactly when its change was committed. The worker (worker.py) runs it soon after,
and again if it fails for a reason that may pass. Job handlers must therefore be safe to run
twice. handlers.py lists every kind of job.
"""
