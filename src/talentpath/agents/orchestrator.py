"""Orchestrator: wire the agents into a LangGraph state machine.

Features:
- **Plan-driven routing**: the planner's `plan` decides which agents run (retrieval and
  job-match are conditional), via LangGraph conditional edges.
- **Bounded retry/handoff**: on a guardrail failure the validator hands back to grounding,
  up to settings.max_retries.
- **Long-term memory**: prior recommendations for a known employee_id are injected at the
  start and the new recommendation is persisted at the end.
- **Fallback**: an equivalent sequential executor runs if langgraph isn't installed.
"""
from __future__ import annotations

from ..config import settings
from ..memory.profile_store import ProfileStore
from .state import AgentState
from . import planner, graph_agent, rag_agent, skillgap_agent, jobmatch_agent, validator

NODE_FNS = {
    "planner": planner.plan,
    "graph_agent": graph_agent.ground,
    "rag_agent": rag_agent.retrieve,
    "skillgap_agent": skillgap_agent.compute_gaps,
    "jobmatch_agent": jobmatch_agent.match,
    "validator": validator.validate,
}


def _passed(state: AgentState) -> bool:
    rep = state.get("guardrail_report", {})
    return bool(rep.get("passed")) or state.get("retries", 0) >= settings.max_retries


def build_graph():
    """Compile the LangGraph app with plan-driven conditional routing + retry."""
    from langgraph.graph import StateGraph, START, END

    g = StateGraph(AgentState)
    for name, fn in NODE_FNS.items():
        g.add_node(name, fn)

    g.add_edge(START, "planner")
    g.add_edge("planner", "graph_agent")

    def after_graph(state: AgentState) -> str:
        return "rag_agent" if "rag_agent" in state.get("plan", []) else "skillgap_agent"

    g.add_conditional_edges("graph_agent", after_graph,
                            {"rag_agent": "rag_agent", "skillgap_agent": "skillgap_agent"})
    g.add_edge("rag_agent", "skillgap_agent")

    def after_skillgap(state: AgentState) -> str:
        return "jobmatch_agent" if "jobmatch_agent" in state.get("plan", []) else "validator"

    g.add_conditional_edges("skillgap_agent", after_skillgap,
                            {"jobmatch_agent": "jobmatch_agent", "validator": "validator"})
    g.add_edge("jobmatch_agent", "validator")

    def after_validator(state: AgentState) -> str:
        return END if _passed(state) else "graph_agent"

    g.add_conditional_edges("validator", after_validator, {"graph_agent": "graph_agent", END: END})
    return g.compile()


def _merge(state: dict, upd: dict) -> None:
    for k, v in upd.items():
        if k in ("tool_calls", "trace") and isinstance(v, list):
            state[k] = state.get(k, []) + v
        else:
            state[k] = v


def _run_sequential(initial: dict) -> dict:
    """LangGraph-free executor honoring the plan and bounded retry."""
    state = dict(initial)
    state.setdefault("tool_calls", [])
    state.setdefault("trace", [])
    state.setdefault("retries", 0)

    _merge(state, NODE_FNS["planner"](state))
    plan = state.get("plan", [])
    attempts = 0
    while True:
        for name in ["graph_agent", "rag_agent", "skillgap_agent", "jobmatch_agent", "validator"]:
            if name in ("rag_agent", "jobmatch_agent") and name not in plan:
                continue
            _merge(state, NODE_FNS[name](state))
        if _passed(state):
            break
        attempts += 1
        if attempts > settings.max_retries + 1:
            break
    return state


def _invoke(initial: dict) -> dict:
    try:
        import langgraph  # noqa: F401
    except ImportError:
        return _run_sequential(initial)
    return build_graph().invoke(initial)


def run(request: str, employee: dict) -> dict:
    """Entry point for the CLI and eval harness, with long-term memory.

    If the employee has an `employee_id`, prior recommendations are loaded and injected,
    and the new recommendation is persisted for next time (retrieval injection on repeats).
    """
    store = ProfileStore(settings.profiles_path)
    eid = employee.get("employee_id")
    prior = store.prior_recommendations(eid) if eid else []

    final = _invoke({"request": request, "employee": employee, "prior_recommendations": prior})

    if eid and final.get("result"):
        rec = {
            "target_occupations": final["result"].get("target_occupations", []),
            "skill_gaps": [g.get("skill") for g in final["result"].get("skill_gaps", [])],
        }
        store.upsert(eid, {"recommendations": prior + [rec]})
    return final
