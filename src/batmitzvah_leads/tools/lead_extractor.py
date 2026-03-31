"""Claude-powered structured lead extraction from Hebrew/English web content."""

import logging
import re
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage
from tenacity import retry, stop_after_attempt, wait_exponential

from batmitzvah_leads.config import settings
from batmitzvah_leads.models.lead import Lead, LeadBatch
from batmitzvah_leads.tools.llm_factory import get_llm

logger = logging.getLogger(__name__)

_PROMPT_PATH = Path(__file__).parent.parent.parent.parent / "prompts" / "lead_extractor.md"

# Keywords that signal a LEAD (family searching) — for chunk filtering
_LEAD_SIGNAL_WORDS = [
    "מחפש", "מחפשת", "ממליץ", "ממליצה", "המלצה", "המלצות",
    "טלפון", "פרטים", "צלם", "looking for", "recommend", "photographer",
    "need", "seeking", "רוצה", "צריכה", "צריך",
]

_CHUNK_SIZE = 800   # characters per chunk
_MAX_CHUNKS = 20    # max chunks to process per document (cost control)


def chunk_and_filter(text: str) -> list[str]:
    """
    MAP step: split text into chunks and keep only those containing lead signals.
    Reduces tokens sent to Claude by ~80%.
    """
    if not text:
        return []

    # Split on natural boundaries
    chunks = re.split(r"\n---\n|\n\n\n", text)
    # Also chunk long paragraphs
    refined: list[str] = []
    for chunk in chunks:
        if len(chunk) <= _CHUNK_SIZE:
            refined.append(chunk)
        else:
            for i in range(0, len(chunk), _CHUNK_SIZE):
                refined.append(chunk[i:i + _CHUNK_SIZE])

    # Filter to only relevant chunks
    relevant = []
    text_lower = text.lower()
    for chunk in refined:
        chunk_lower = chunk.lower()
        if any(signal in chunk_lower for signal in _LEAD_SIGNAL_WORDS):
            relevant.append(chunk.strip())

    return relevant[:_MAX_CHUNKS]


def _load_system_prompt() -> str:
    if _PROMPT_PATH.exists():
        return _PROMPT_PATH.read_text(encoding="utf-8")
    return _DEFAULT_SYSTEM_PROMPT


async def extract_leads_from_content(
    content: str,
    source_url: str,
    source_platform: str = "other",
    run_id: str = "",
    llm_provider: str = "anthropic",
    llm_model: str = "",
    llm_api_key: str = "",
) -> LeadBatch:
    """
    Extract structured lead records from Hebrew/English web content.
    Only passes filtered relevant chunks to Claude (cost optimization).
    """
    chunks = chunk_and_filter(content)
    if not chunks:
        return LeadBatch(leads=[], extraction_notes="no relevant chunks found")

    filtered_text = "\n---\n".join(chunks)

    model = llm_model or settings.claude_model
    llm = get_llm(llm_provider, model, llm_api_key, temperature=0.0, max_tokens=3000)

    user_content = f"""URL: {source_url}
פלטפורמה: {source_platform}

תוכן (עברית/אנגלית — כבר סונן לקטעים רלוונטיים):
{filtered_text}

חלץ לידים (משפחות המחפשות צלם לבת מצווה) לפי ה-Schema."""

    system_prompt = _load_system_prompt()
    messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_content)]

    @retry(stop=stop_after_attempt(4), wait=wait_exponential(multiplier=2, min=15, max=90))
    async def _invoke():
        return await llm.with_structured_output(LeadBatch).ainvoke(messages)

    try:
        result: LeadBatch = await _invoke()

        # Enrich extracted leads with source metadata
        for lead in result.leads:
            lead.source_url = source_url
            lead.source_platform = source_platform
            lead.run_id = run_id
            # Keep raw_snippet to at most 500 chars
            if lead.raw_snippet:
                lead.raw_snippet = lead.raw_snippet[:500]

        return result
    except Exception as exc:
        logger.warning("Lead extraction failed for %s: %s", source_url, exc)
        return LeadBatch(leads=[], extraction_notes=f"extraction error: {exc}")


_DEFAULT_SYSTEM_PROMPT = """אתה מומחה לזיהוי לידים בעברית ואנגלית.
תפקידך: לחלץ **רק** רשומות של משפחות המחפשות צלם לאירוע בת מצווה — לא ספקים.

## ליד תקין (POSITIVE):
- אמא/אבא/ילדה שמחפשים/שואלים/מבקשים המלצה על צלם
- דוגמה: "מחפשת צלם לבת מצווה של הבת שלי ביוני 2025 בתל אביב"
- דוגמה: "מי ממליץ על צלם טוב לבת מצווה? יש לנו אירוע בחיפה"

## לא ליד — NEGATIVE (התעלם לחלוטין):
- פוסט של צלם שמציע/מפרסם/מוכר את שירותיו → לא ליד
- ביקורת על צלם שכבר שכרו → לא ליד
- מאמר עיתונאי על בת מצווה → לא ליד
- מודעת אולם/קייטרינג/שמלות → לא ליד (אלא אם מוזכר חיפוש צלם)

## Schema — עבור כל ליד תקין:
- name: שם הפונה (אם מופיע)
- phone: מספר טלפון ישראלי (אם מופיע)
- email: אימייל (אם מופיע)
- facebook_url: קישור לפרופיל/פוסט (אם מופיע)
- event_location: עיר בישראל
- event_date: תאריך או חודש/עונה משוערת
- raw_snippet: הציטוט המקורי בעברית (עד 500 תווים)
- confidence: רמת ביטחון 0–1 (1.0 = ליד ברור עם פרטי קשר)

## פלט: JSON בפורמט LeadBatch בלבד. אם אין לידים — החזר {"leads": [], "extraction_notes": "..."}.
"""
