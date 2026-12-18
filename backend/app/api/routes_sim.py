"""Simulator: replay sample payloads through the same pipeline real webhooks use."""
import os

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request
from pydantic import BaseModel

from app.api import pipeline, ratelimit
from app.channels import from_instagram, from_telegram, from_website
from app.channels.contacts import PayloadError

router = APIRouter(prefix="/api/simulate", tags=["simulator"])


class Sim(BaseModel):
    source: str                    # instagram | website | telegram
    payload: dict


@router.post("", status_code=202)
def simulate(sim: Sim, bg: BackgroundTasks, request: Request):
    ratelimit.check(request)
    if os.getenv("ALLOW_SIMULATOR", "1") != "1":
        raise HTTPException(403, "simulator disabled")
    try:
        leads = {"instagram": from_instagram, "website": lambda p: [from_website(p)],
                 "telegram": lambda p: [from_telegram(p)]}[sim.source](sim.payload)
    except KeyError:
        raise HTTPException(422, "source must be instagram, website or telegram")
    except PayloadError as e:
        raise HTTPException(422, str(e))
    for lead in leads:
        bg.add_task(pipeline.handle, lead)
    return {"accepted": len(leads)}
