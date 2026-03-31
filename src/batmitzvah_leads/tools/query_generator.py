"""Claude-powered Hebrew+English search query generator."""

import logging
from pathlib import Path
from typing import Optional

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

from batmitzvah_leads.config import settings
from batmitzvah_leads.models.search import SearchQuery
from batmitzvah_leads.tools.llm_factory import get_llm

logger = logging.getLogger(__name__)

_PROMPT_PATH = Path(__file__).parent.parent.parent.parent / "prompts" / "query_generator.md"


class QueryList(BaseModel):
    queries: list[SearchQuery]


def _load_system_prompt() -> str:
    if _PROMPT_PATH.exists():
        return _PROMPT_PATH.read_text(encoding="utf-8")
    return _DEFAULT_SYSTEM_PROMPT


async def generate_queries(
    location_filter: str = "",
    reflection_notes: str = "",
    existing_query_count: int = 0,
    llm_provider: str = "anthropic",
    llm_model: str = "",
    llm_api_key: str = "",
) -> list[SearchQuery]:
    """
    Use LLM to generate a diverse set of Hebrew+English search queries
    for finding bat mitzvah photography leads.

    Args:
        location_filter: Optional city filter (e.g., "תל אביב").
        reflection_notes: Feedback from the Reflection node (what was missing).
        existing_query_count: Number of queries already generated this run.
        llm_provider: LLM provider ("anthropic", "openai", "google").
        llm_model: Model name (empty = use provider default from settings).
        llm_api_key: API key (empty = use env var).
    """
    model = llm_model or settings.claude_model
    llm = get_llm(llm_provider, model, llm_api_key, temperature=0.3, max_tokens=2000)

    user_content = f"""צור {settings.max_search_queries} שאילתות חיפוש למציאת משפחות המחפשות צלם לבת מצווה בישראל.

{'סנן לעיר/אזור: ' + location_filter if location_filter else ''}
{'הערות מהסבב הקודם: ' + reflection_notes if reflection_notes else ''}
{'שאילתות שכבר נוצרו: ' + str(existing_query_count) + ' — צור שאילתות שונות לגמרי.' if existing_query_count > 0 else ''}

החזר JSON בלבד בפורמט:
{{"queries": [{{"query": "...", "category": "direct_hebrew|forum|social|temporal|adjacent|hot_leads", "language": "he|en|mixed", "priority": 1-10}}]}}
"""

    system_prompt = _load_system_prompt()
    messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_content)]

    try:
        llm_with_structure = llm.with_structured_output(QueryList)
        result: QueryList = await llm_with_structure.ainvoke(messages)
        return result.queries
    except Exception as exc:
        logger.warning("Query generation failed: %s — using fallback queries.", exc)
        return _fallback_queries(location_filter)


def _fallback_queries(location: str = "") -> list[SearchQuery]:
    loc = location or "ישראל"
    return [
        SearchQuery(query=f'מחפשת צלם לבת מצווה {loc}', category="direct_hebrew", language="he", priority=1),
        SearchQuery(query=f'צלם לבת מצווה {loc} המלצה', category="direct_hebrew", language="he", priority=1),
        SearchQuery(query='site:ynet.co.il "צלם" "בת מצווה"', category="forum", language="he", priority=2),
        SearchQuery(query='site:walla.co.il "צלם בת מצווה" המלצה', category="forum", language="he", priority=2),
        SearchQuery(query='site:baby-center.co.il "בת מצווה" "צלם"', category="forum", language="he", priority=2),
        SearchQuery(query='site:facebook.com "צלם לבת מצווה"', category="social", language="he", priority=3),
        SearchQuery(query='"bat mitzvah photographer" "Israel" "looking for"', category="social", language="en", priority=3),
        SearchQuery(query='"בת מצווה" "צלם" 2025 המלצה', category="temporal", language="he", priority=2),
        SearchQuery(query='"שמלת בת מצווה" 2025', category="hot_leads", language="he", priority=1),
        SearchQuery(query='"מועדון בת מצווה"', category="hot_leads", language="he", priority=2),
    ]


_DEFAULT_SYSTEM_PROMPT = """אתה מומחה לשיווק ולמציאת לידים בשוק הישראלי.
תפקידך ליצור שאילתות חיפוש אפקטיביות שימצאו משפחות המחפשות צלם לאירועי בת מצווה.
השאילתות צריכות לכסות 6 קטגוריות: direct_hebrew, forum, social, temporal, adjacent, hot_leads.
hot_leads = ביטויים שמראים כוונת רכישה מוקדמת (שמלה, אולם, מועדון) — לידים חמים לפני שחיפשו צלם.
החזר תמיד JSON תקין בלבד.
"""
