"""Conditional routing logic for the LangGraph state graph."""

from batmitzvah_leads.agent.state import AgentState


def should_continue(state: AgentState) -> str:
    """
    Route from the 'reflect' node:
    - 'plan_queries'  → need more leads, iterate
    - 'export'        → done, proceed to export
    """
    if state.get("should_continue", False):
        return "plan_queries"
    return "export"
