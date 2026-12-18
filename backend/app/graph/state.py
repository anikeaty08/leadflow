"""Shared state flowing through the LangGraph agents."""
import operator
from typing import Annotated, TypedDict


class GState(TypedDict, total=False):
    lead_id: str
    guard: dict
    extraction: dict
    fallback: bool            # extraction came from the rule-based fallback
    asked: bool               # clarification already requested
    settled: bool             # clarification stage finished, go score
    no_reply: bool            # clarification timed out / unanswered
    score: dict
    route: str                # book_meeting | follow_up | nurture | park | human_review | opted_out | noop
    human_reason: str
    trail: Annotated[list[str], operator.add]   # visible execution path for the UI/audit
