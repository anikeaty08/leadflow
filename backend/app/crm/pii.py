"""Mask personal data before it reaches logs, audit rows or traces."""
import re

_EMAIL = re.compile(r"([\w.+-])[\w.+-]*@([\w-])[\w-]*(\.[\w.-]+)")
_PHONE = re.compile(r"(\+?\d{2})[\d\s-]{6,12}(\d{2})")


def mask_email(e: str | None) -> str | None:
    return _EMAIL.sub(r"\1***@\2***\3", e) if e else e


def mask_phone(p: str | None) -> str | None:
    return _PHONE.sub(r"\1******\2", p) if p else p


def mask_text(t: str | None) -> str | None:
    return mask_phone(mask_email(t)) if t else t


def mask_obj(o):
    """Recursively mask strings inside dicts/lists (for audit payloads)."""
    if isinstance(o, str):
        return mask_text(o)
    if isinstance(o, dict):
        return {k: mask_obj(v) for k, v in o.items() if k not in ("raw",)}
    if isinstance(o, list):
        return [mask_obj(v) for v in o]
    return o
