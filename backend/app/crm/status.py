"""Lead status flow, enforced in code (not in prompts)."""
from app.schemas import Status as S


class InvalidTransition(Exception):
    pass


ALLOWED: dict[S, set[S]] = {
    S.new: {S.qualifying, S.handed_over, S.opted_out, S.closed},
    S.qualifying: {S.qualifying, S.scored, S.handed_over, S.opted_out, S.closed},
    S.scored: {S.follow_up_sent, S.nurture, S.handed_over, S.opted_out, S.closed, S.qualifying},
    S.follow_up_sent: {S.follow_up_sent, S.meeting_booked, S.qualifying, S.handed_over,
                       S.nurture, S.opted_out, S.closed},
    S.meeting_booked: {S.handed_over, S.closed, S.opted_out},
    S.nurture: {S.qualifying, S.follow_up_sent, S.handed_over, S.opted_out, S.closed},
    S.handed_over: {S.closed, S.opted_out, S.follow_up_sent, S.nurture, S.meeting_booked},
    S.closed: {S.qualifying},       # a closed lead can re-open on a new enquiry
    S.opted_out: set(),             # terminal: nothing automated ever again
}


def check(current: S | str, target: S | str) -> S:
    cur, tgt = S(current), S(target)
    if tgt not in ALLOWED[cur]:
        raise InvalidTransition(f"{cur.value} -> {tgt.value} is not allowed")
    return tgt
