"""LangGraph SQLite checkpointer factory."""

from langgraph.checkpoint.sqlite import SqliteSaver

from batmitzvah_leads.config import settings


def get_checkpointer() -> SqliteSaver:
    """Return a SqliteSaver connected to the checkpoint DB."""
    return SqliteSaver.from_conn_string(settings.checkpoint_db_path)
