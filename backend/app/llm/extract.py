"""Schema-validated LLM extraction with timeout, retry, repair and fallback.

Attempt 1: structured output parsed straight into the Pydantic `Extraction`.
Attempt 2+: same call plus a repair note quoting the validation error.
All attempts failed / timed out -> deterministic heuristic extractor, with
confidence capped so the lead leans towards human review, and an error-queue row.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field

from pydantic import ValidationError

from app.config import get_settings
from app.llm import heuristic
from app.prompts import registry
from app.schemas import Extraction


@dataclass
class ExtractionRun:
    data: Extraction
    model: str
    prompt_version: str
    attempts: int
    fallback: bool
    latency_ms: int
    tokens_in: int = 0
    tokens_out: int = 0
    errors: list[str] = field(default_factory=list)


_client = None


def client():
    global _client
    if _client is None:
        from openai import OpenAI
        s = get_settings()
        _client = OpenAI(api_key=s.openai_api_key, timeout=s.llm_timeout_s, max_retries=0)
    return _client


def _call(model: str, system: str, user: str, repair: str | None):
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    if repair:
        msgs.append({"role": "user", "content": (
            "Your previous output was rejected by the validator: " + repair +
            "\nReturn the corrected JSON object for the same lead, matching the schema exactly.")})
    kw = {"reasoning": {"effort": "low"}} if model.startswith(("gpt-5", "o")) else {"temperature": 0}
    return client().responses.parse(model=model, input=msgs, text_format=Extraction, **kw)


def extract(text: str, channel: str = "unknown", *, model: str | None = None,
            prompt_version: str | None = None) -> ExtractionRun:
    s = get_settings()
    model = model or s.llm_model
    pv = prompt_version or s.prompt_version
    t0 = time.perf_counter()
    if s.llm_mode == "off" or not s.openai_api_key:
        return ExtractionRun(heuristic.extract(text), "heuristic", "rules", 0, True,
                             int((time.perf_counter() - t0) * 1000))

    prompt = registry.get(pv)
    user = registry.user_message(text, channel)
    errors: list[str] = []
    tin = tout = 0
    repair = None
    for attempt in range(1, s.llm_max_attempts + 1):
        try:
            resp = _call(model, prompt.system, user, repair)
            if resp.usage:
                tin += resp.usage.input_tokens
                tout += resp.usage.output_tokens
            parsed = resp.output_parsed
            if parsed is None:  # refusal or empty output
                raise ValueError("model returned no parsable output")
            data = Extraction.model_validate(parsed.model_dump())
            return ExtractionRun(data, model, pv, attempt, False,
                                 int((time.perf_counter() - t0) * 1000), tin, tout, errors)
        except (ValidationError, ValueError, json.JSONDecodeError) as e:
            errors.append(f"malformed: {str(e)[:200]}")
            repair = str(e)[:500]
        except Exception as e:  # timeouts, rate limits, 5xx: back off and retry
            errors.append(f"{type(e).__name__}: {str(e)[:200]}")
            time.sleep(min(2 ** attempt * 0.5, 4))

    data = heuristic.extract(text)
    data.extraction_confidence = min(data.extraction_confidence, 0.45)
    return ExtractionRun(data, f"heuristic(after {model})", "rules", s.llm_max_attempts, True,
                         int((time.perf_counter() - t0) * 1000), tin, tout, errors)
