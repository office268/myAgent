"""LangGraph StateGraph definition — wires all nodes together."""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from batmitzvah_leads.agent.edges import should_continue
from batmitzvah_leads.agent.nodes import (
    batch_search,
    chunk_filter,
    deep_scrape,
    extract_leads,
    persist_leads,
    plan_queries,
    reflect,
    score_and_deduplicate,
)
from batmitzvah_leads.agent.state import AgentState
from batmitzvah_leads.config import settings
from batmitzvah_leads.memory.checkpointer import get_checkpointer



def _export_node(state: AgentState) -> dict:
    """Terminal node — export is handled by pipeline/runner.py."""
    return {"messages": []}


def build_graph(human_review: bool = False):
    """
    Build and compile the LangGraph StateGraph.

    Args:
        human_review: If True, add interrupt_before the export node
                      so a human can approve/reject leads via CLI.
    """
    builder = StateGraph(AgentState)

    # Register nodes
    builder.add_node("plan_queries", plan_queries)
    builder.add_node("batch_search", batch_search)
    builder.add_node("chunk_filter", chunk_filter)
    builder.add_node("deep_scrape", deep_scrape)
    builder.add_node("extract_leads", extract_leads)
    builder.add_node("score_and_deduplicate", score_and_deduplicate)
    builder.add_node("persist_leads", persist_leads)
    builder.add_node("reflect", reflect)
    builder.add_node("export", _export_node)

    # Linear edges
    builder.add_edge(START, "plan_queries")
    builder.add_edge("plan_queries", "batch_search")
    builder.add_edge("batch_search", "chunk_filter")
    builder.add_edge("chunk_filter", "deep_scrape")
    builder.add_edge("deep_scrape", "extract_leads")
    builder.add_edge("extract_leads", "score_and_deduplicate")
    builder.add_edge("score_and_deduplicate", "persist_leads")
    builder.add_edge("persist_leads", "reflect")
    builder.add_edge("export", END)

    # Conditional edge from reflect
    builder.add_conditional_edges(
        "reflect",
        should_continue,
        {"plan_queries": "plan_queries", "export": "export"},
    )

    # Compile with in-memory checkpointer (stateless between runs)
    checkpointer = get_checkpointer()
    interrupt_nodes = ["export"] if human_review else []

    return builder.compile(
        checkpointer=checkpointer,
        interrupt_before=interrupt_nodes,
    )
