import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sse_starlette.sse import EventSourceResponse

from app import _compat  # noqa: F401
from app.api import events, routes_leads, routes_review, routes_sim, routes_webhooks
from app.channels import telegram_poller
from app.config import get_settings
from app import scheduler
from app.crm.db import init_db


def create_app() -> FastAPI:
    @asynccontextmanager
    async def lifespan(_):
        init_db()
        events.bind_loop(asyncio.get_running_loop())
        stop = telegram_poller.start()
        sweeper = scheduler.start()
        yield
        sweeper.set()
        if stop:
            stop.set()

    app = FastAPI(title="Leadflow", version="1.0", lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=[get_settings().frontend_origin, "http://localhost:3000"],
                       allow_methods=["*"], allow_headers=["*"])
    for r in (routes_webhooks.router, routes_leads.router, routes_review.router, routes_review.leads_router, routes_sim.router):
        app.include_router(r)

    @app.get("/health")
    def health():
        return {"ok": True}

    @app.get("/api/stream")
    async def stream():
        q = events.subscribe()

        async def gen():
            try:
                while True:
                    try:
                        yield {"data": await asyncio.wait_for(q.get(), 15)}
                    except asyncio.TimeoutError:
                        yield {"comment": "keepalive"}
            finally:
                events.unsubscribe(q)
        return EventSourceResponse(gen())

    return app


app = create_app()
