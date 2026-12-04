import os
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import update

from app.api.routes import router
from app.models import Base, Job, Session, User, engine
from app.workers.local import loop


@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    with Session.begin() as db:
        if not db.get(User, 1):
            db.add(User(id=1, name="Local researcher"))
        db.execute(
            update(Job)
            .where(Job.status == "running")
            .values(
                status="failed",
                log="Worker interrupted before atomic result commit; submit again.",
            )
        )
    stop = threading.Event()
    worker = threading.Thread(target=loop, args=(stop,), daemon=True)
    if os.getenv("MOLGEN_WORKER", "1") == "1":
        worker.start()
    yield
    stop.set()
    if worker.is_alive():
        worker.join(3)


app = FastAPI(
    title="MolGen Intelligence",
    version="0.1.0",
    lifespan=lifespan,
    openapi_url="/api/openapi.json",
)
app.include_router(router)


@app.exception_handler(ValueError)
async def invalid(request: Request, exc: ValueError):
    return JSONResponse({"detail": str(exc)}, status_code=422)
