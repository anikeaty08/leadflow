"""Webhook authentication: HMAC-SHA256 over the raw body (Meta's X-Hub-Signature-256 format)."""
import hashlib
import hmac

from fastapi import HTTPException, Request

from app.config import get_settings


def sign(body: bytes, secret: str) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


async def verify_signature(request: Request) -> bytes:
    body = await request.body()
    secret = get_settings().webhook_shared_secret
    if secret == "change-me":            # local dev default: unsigned allowed, never in production
        return body
    got = request.headers.get("x-hub-signature-256", "")
    if not hmac.compare_digest(got, sign(body, secret)):
        raise HTTPException(401, "bad signature")
    return body
