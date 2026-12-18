import json

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse

from app.api import pipeline
from app.api.security import verify_signature
from app.channels import PayloadError, from_instagram, from_telegram, from_website
from app.config import get_settings

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


async def _json(request: Request) -> dict:
    body = await verify_signature(request)
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        raise HTTPException(400, "invalid json")


def _run(leads, bg: BackgroundTasks):
    for lead in leads:
        bg.add_task(pipeline.handle, lead)
    return {"accepted": len(leads)}


@router.get("/instagram")
def instagram_verify(hub_mode: str = Query(None, alias="hub.mode"), hub_challenge: str = Query(None, alias="hub.challenge"),
                     hub_verify_token: str = Query(None, alias="hub.verify_token")):
    """Meta's subscription handshake."""
    if hub_mode == "subscribe" and hub_verify_token == get_settings().webhook_shared_secret:
        return PlainTextResponse(hub_challenge or "")
    raise HTTPException(403, "verify token mismatch")


@router.post("/instagram", status_code=202)
async def instagram(request: Request, bg: BackgroundTasks):
    try:
        return _run(from_instagram(await _json(request)), bg)
    except PayloadError as e:
        raise HTTPException(422, str(e))


@router.post("/website", status_code=202)
async def website(request: Request, bg: BackgroundTasks):
    try:
        return _run([from_website(await _json(request))], bg)
    except PayloadError as e:
        raise HTTPException(422, str(e))


@router.post("/telegram", status_code=202)
async def telegram(request: Request, bg: BackgroundTasks):
    try:
        return _run([from_telegram(await _json(request))], bg)
    except PayloadError:
        return {"accepted": 0}          # non-text updates (stickers, joins) are ignored, not errors
