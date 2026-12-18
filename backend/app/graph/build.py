"""Supervisor graph wiring the agents together (LangGraph).

guard -> qualify -> clarify(interrupt) -> score -> route -> {booking | follow-up | nurture | handover}
Sensitive and opt-out leads short-circuit from guard/qualify.
"""
import sqlite3

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph

from app.config import get_settings
from app.graph.nodes.actions import (booking_agent, followup_agent, handover_agent, nurture_agent,
                                     opt_out_agent)
from app.graph.nodes.clarify_node import after_clarify, clarify_node
from app.graph.nodes.guard_node import after_guard, guard_node
from app.graph.nodes.qualify_node import after_qualify, qualify_node
from app.graph.nodes.route_node import after_route, route_node
from app.graph.nodes.score_node import score_node
from app.graph.state import GState


def build_graph(checkpointer=None):
    g = StateGraph(GState)
    for name, fn in (("guard", guard_node), ("qualify", qualify_node), ("clarify", clarify_node),
                     ("score", score_node), ("route", route_node), ("book_meeting", booking_agent),
                     ("follow_up", followup_agent), ("nurture", nurture_agent), ("park", nurture_agent),
                     ("handover", handover_agent), ("opt_out", opt_out_agent)):
        g.add_node(name, fn)
    g.add_edge(START, "guard")
    g.add_conditional_edges("guard", after_guard, {"end": END, "opt_out": "opt_out", "handover": "handover", "qualify": "qualify"})
    g.add_conditional_edges("qualify", after_qualify, {"opt_out": "opt_out", "handover": "handover", "clarify": "clarify"})
    g.add_conditional_edges("clarify", after_clarify, {"qualify": "qualify", "score": "score"})
    g.add_edge("score", "route")
    g.add_conditional_edges("route", after_route, {
        "book_meeting": "book_meeting", "follow_up": "follow_up", "nurture": "nurture",
        "park": "park", "human_review": "handover"})
    for n in ("book_meeting", "follow_up", "nurture", "park", "handover", "opt_out"):
        g.add_edge(n, END)
    return g.compile(checkpointer=checkpointer)


_graph = None


def get_graph():
    global _graph
    if _graph is None:
        path = get_settings().database_url.replace("sqlite:///", "") if get_settings().database_url.startswith("sqlite") else "checkpoints.db"
        conn = sqlite3.connect(path.replace(".db", "_graph.db"), check_same_thread=False)
        _graph = build_graph(SqliteSaver(conn))
    return _graph


def reset_graph():
    global _graph
    _graph = None
