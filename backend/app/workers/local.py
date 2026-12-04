"""One embedded worker per local installation. Job outputs and terminal state commit together."""

import json
import logging

from app.models import Job, Session
from app.pipelines.jobs import execute
from sqlalchemy import select, update

logger = logging.getLogger("molgen.worker")


def fail(job_id, detail):
    with Session.begin() as db:
        db.execute(
            update(Job)
            .where(Job.id == job_id, Job.status == "running")
            .values(status="failed", log=detail[-6000:])
        )


def tick():
    with Session.begin() as db:
        job_id = db.scalar(
            select(Job.id).where(Job.status == "queued").order_by(Job.id).limit(1)
        )
        if job_id is None:
            return False
        claimed = db.execute(
            update(Job)
            .where(Job.id == job_id, Job.status == "queued")
            .values(status="running", log="Worker started")
        )
        if claimed.rowcount != 1:
            return True
    try:
        with Session.begin() as db:
            job = db.get(Job, job_id)
            result = execute(db, job)
            done = db.execute(
                update(Job)
                .where(Job.id == job_id, Job.status == "running")
                .values(status="completed", result=result, log="Completed")
            )
            if done.rowcount != 1:
                raise RuntimeError("Result discarded after cancellation")
        logger.info(json.dumps({"job_id": job_id, "event": "completed"}))
    except Exception as exc:
        logger.exception(json.dumps({"job_id": job_id, "event": "failed"}))
        fail(job_id, f"{type(exc).__name__}: {exc}")
    return True


def loop(stop):
    while not stop.is_set():
        try:
            if not tick():
                stop.wait(0.35)
        except Exception:
            logger.exception("Worker loop failed")
            stop.wait(1)
