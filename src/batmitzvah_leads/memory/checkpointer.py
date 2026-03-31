"""In-memory LangGraph checkpointer — no persistence between runs."""

from langgraph.checkpoint.memory import MemorySaver


def get_checkpointer() -> MemorySaver:
    """Return an in-memory checkpointer. State is lost when the process exits."""
    return MemorySaver()
