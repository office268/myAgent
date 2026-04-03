"""All 8 LangGraph node functions for the bat mitzvah lead finder agent."""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from batmitzvah_leads.agent.state import AgentState
from batmitzvah_leads.config import settings
from batmitzvah_leads.memory.lead_store import LeadStore
from batmitzvah_leads.memory.vector_store import VectorStore
from batmitzvah_leads.models.lead import Lead
from batmitzvah_leads.tools.lead_extractor import extract_leads_from_content
from batmitzvah_leads.tools.llm_factory import get_llm
from batmitzvah_leads.tools.playwright_scraper import load_scraped_file, scrape_urls_batch
from batmitzvah_leads.tools.phone_validator import normalize_israeli_phone
from batmitzvah_leads.tools.query_generator import generate_queries
from batmitzvah_leads.tools.tavily_search import tavily_search_batch
from batmitzvah_leads.tools.serp_search import serp_search

logger = logging.getLogger(__name__)

# Limit concurrent Claude API calls to avoid 30K tokens/min rate limit
_LLM_SEMAPHORE = asyncio.Semaphore(3)

_FORUM_DOMAINS = {
    "ynet.co.il", "walla.co.il", "mako.co.il",
    "baby-center.co.il", "momsisrael.co.il", "tapuz.co.il",
}

_MAJOR_CITIES = {
    "תל אביב", "חיפה", "ירושלים", "באר שבע", "ראשון לציון",
    "פתח תקווה", "נתניה", "אשדוד", "רמת גן", "הרצליה",
    "כפר סבא", "רעננה", "בני ברק", "חולון", "בת ים",
}

_TRUSTED_PLATFORMS = {"ynet": 10, "walla": 10, "mako": 8, "baby-center": 8,
                       "momsisrael": 8, "tapuz": 7, "facebook": 5, "instagram": 4}


# ────────────────────────────────────────────────────────────────────────
# NODE 1: plan_queries
# ────────────────────────────────────────────────────────────────────────

async def plan_queries(state: AgentState) -> dict[str, Any]:
    """Generate a diverse set of Hebrew+English search queries."""
    logger.info("Node: plan_queries (iteration=%d)", state.get("iteration", 0))

    queries = await generate_queries(
        location_filter=state.get("location_filter", ""),
        reflection_notes=state.get("reflection_notes", ""),
        existing_query_count=len(state.get("search_queries", [])),
        llm_provider=state.get("llm_provider", "anthropic"),
        llm_model=state.get("llm_model", ""),
        llm_api_key=state.get("llm_api_key", ""),
    )
    query_strings = [q.query for q in queries]

    new_iter = state.get("iteration", 0) + 1
    logger.info("__SUMMARY__ %s", json.dumps({"node": "plan_queries", "iteration": new_iter,
        "data": {"queries": len(query_strings)}}, ensure_ascii=False))
    return {
        "search_queries": query_strings,
        "messages": [AIMessage(content=f"Generated {len(query_strings)} search queries.")],
        "iteration": new_iter,
    }


# ────────────────────────────────────────────────────────────────────────
# NODE 2: batch_search
# ────────────────────────────────────────────────────────────────────────

async def batch_search(state: AgentState) -> dict[str, Any]:
    """Run all queries via Tavily (parallel) + SerpAPI fallback."""
    logger.info("Node: batch_search (%d queries)", len(state.get("search_queries", [])))

    queries = state.get("search_queries", [])
    results = await tavily_search_batch(queries)

    # Supplement with SerpAPI for queries that returned nothing from Tavily
    found_urls = {r.url for r in results}
    for query in queries:
        serp_results = serp_search(query, num=5)
        for r in serp_results:
            if r.url not in found_urls:
                results.append(r)
                found_urls.add(r.url)

    raw = [r.model_dump() for r in results]
    logger.info("batch_search: %d total results", len(raw))
    logger.info("__SUMMARY__ %s", json.dumps({"node": "batch_search",
        "data": {"queries": len(queries), "results": len(raw)}}, ensure_ascii=False))
    return {
        "raw_search_results": raw,
        "messages": [AIMessage(content=f"Retrieved {len(raw)} search results.")],
    }


# ────────────────────────────────────────────────────────────────────────
# NODE 3: chunk_filter
# ────────────────────────────────────────────────────────────────────────

async def chunk_filter(state: AgentState) -> dict[str, Any]:
    """
    MAP step: pre-filter search result content for lead signals
    before sending to Claude — reduces token cost by ~80%.
    Content is already stored in SearchResult.raw_content.
    """
    from batmitzvah_leads.tools.lead_extractor import chunk_and_filter

    logger.info("Node: chunk_filter")
    results = state.get("raw_search_results", [])
    filtered = []
    for r in results:
        content = r.get("raw_content", "") or r.get("snippet", "")
        chunks = chunk_and_filter(content)
        r_copy = dict(r)
        if chunks:
            r_copy["filtered_content"] = "\n---\n".join(chunks)
        else:
            # Fallback: no keyword match but include snippet anyway — let Claude decide
            snippet = r.get("snippet", "").strip()
            if snippet:
                r_copy["filtered_content"] = snippet
            else:
                continue  # truly empty result, skip
        filtered.append(r_copy)

    logger.info("chunk_filter: %d/%d results kept (keyword-matched or snippet fallback)", len(filtered), len(results))
    logger.info("__SUMMARY__ %s", json.dumps({"node": "chunk_filter",
        "data": {"total": len(results), "kept": len(filtered)}}, ensure_ascii=False))
    return {
        "raw_search_results": filtered,
        "messages": [AIMessage(content=f"Filtered to {len(filtered)} results with lead signals.")],
    }


# ────────────────────────────────────────────────────────────────────────
# NODE 4: deep_scrape
# ────────────────────────────────────────────────────────────────────────

async def deep_scrape(state: AgentState) -> dict[str, Any]:
    """
    Playwright scrape for high-value Israeli forum URLs.
    Saves HTML to files; stores only paths in state.
    Does NOT scrape Facebook/Instagram directly.
    """
    logger.info("Node: deep_scrape")
    results = state.get("raw_search_results", [])
    run_id = state.get("run_id", "default")

    forum_urls = [
        r["url"] for r in results
        if any(d in r.get("url", "") for d in _FORUM_DOMAINS)
    ][:settings.scraper_max_pages]

    scraped = await scrape_urls_batch(forum_urls, run_id=run_id)
    file_paths = [s["file_path"] for s in scraped if s.get("file_path")]

    logger.info("deep_scrape: scraped %d pages → %d files", len(scraped), len(file_paths))
    logger.info("__SUMMARY__ %s", json.dumps({"node": "deep_scrape",
        "data": {"urls": len(forum_urls), "scraped": len(file_paths)}}, ensure_ascii=False))
    return {
        "scrape_file_paths": file_paths,
        "messages": [AIMessage(content=f"Scraped {len(file_paths)} forum pages.")],
    }


# ────────────────────────────────────────────────────────────────────────
# NODE 5: extract_leads
# ────────────────────────────────────────────────────────────────────────

async def _extract_with_semaphore(
    content: str, source_url: str, source_platform: str, run_id: str,
    llm_provider: str = "anthropic", llm_model: str = "", llm_api_key: str = "",
):
    """Wrap extract call in semaphore to limit concurrent LLM API requests."""
    async with _LLM_SEMAPHORE:
        return await extract_leads_from_content(
            content=content,
            source_url=source_url,
            source_platform=source_platform,
            run_id=run_id,
            llm_provider=llm_provider,
            llm_model=llm_model,
            llm_api_key=llm_api_key,
        )


async def extract_leads(state: AgentState) -> dict[str, Any]:
    """Extract structured Lead objects from search results + scraped files."""
    logger.info("Node: extract_leads")
    run_id = state.get("run_id", "")
    llm_provider = state.get("llm_provider", "anthropic")
    llm_model = state.get("llm_model", "")
    llm_api_key = state.get("llm_api_key", "")
    all_leads: list[Lead] = []

    # Limit to top 50 results to stay within token budget
    search_results = state.get("raw_search_results", [])[:50]
    logger.info("extract_leads: processing %d search results (capped at 50)", len(search_results))

    # Extract from search results (filtered_content)
    extract_tasks = []
    for r in search_results:
        content = r.get("filtered_content", r.get("raw_content", r.get("snippet", "")))
        if content:
            extract_tasks.append(
                _extract_with_semaphore(
                    content=content,
                    source_url=r.get("url", ""),
                    source_platform=r.get("source_platform", "other"),
                    run_id=run_id,
                    llm_provider=llm_provider,
                    llm_model=llm_model,
                    llm_api_key=llm_api_key,
                )
            )

    # Extract from scraped files
    for file_path in state.get("scrape_file_paths", []):
        text = load_scraped_file(file_path)
        if text:
            try:
                data = json.loads(Path(file_path).read_text(encoding="utf-8"))
                url = data.get("url", file_path)
            except Exception:
                url = file_path
            extract_tasks.append(
                _extract_with_semaphore(
                    content=text,
                    source_url=url,
                    source_platform="forum",
                    run_id=run_id,
                    llm_provider=llm_provider,
                    llm_model=llm_model,
                    llm_api_key=llm_api_key,
                )
            )

    logger.info("extract_leads: running %d extraction tasks (max 3 concurrent)", len(extract_tasks))
    batches = await asyncio.gather(*extract_tasks, return_exceptions=True)
    for batch in batches:
        if hasattr(batch, "leads"):
            all_leads.extend(batch.leads)
        elif isinstance(batch, Exception):
            logger.warning("Extract task error: %s", batch)

    logger.info("extract_leads: extracted %d raw leads", len(all_leads))
    logger.info("__SUMMARY__ %s", json.dumps({"node": "extract_leads",
        "data": {"tasks": len(extract_tasks), "extracted": len(all_leads)}}, ensure_ascii=False))
    return {
        "extracted_leads": [lead.model_dump() for lead in all_leads],
        "messages": [AIMessage(content=f"Extracted {len(all_leads)} potential leads.")],
    }


# ────────────────────────────────────────────────────────────────────────
# NODE 6: score_and_deduplicate
# ────────────────────────────────────────────────────────────────────────

async def score_and_deduplicate(state: AgentState) -> dict[str, Any]:
    """Score leads and run 3-stage deduplication."""
    logger.info("Node: score_and_deduplicate")
    lead_dicts = state.get("extracted_leads", [])
    store = LeadStore()
    vector_store = VectorStore()

    scored: list[Lead] = []
    for d in lead_dicts:
        lead = Lead(**d)

        # Normalize + validate phone
        if lead.phone:
            normalized = normalize_israeli_phone(lead.phone)
            if normalized:
                lead.phone_normalized = normalized
            else:
                lead.phone = None  # discard invalid phone

        # Compute hashes
        lead.compute_hashes()

        # Stage 1 & 2: fast SQLite dedup
        if lead.phone_hash and store.phone_hash_exists(lead.phone_hash):
            lead.is_duplicate = True
            continue
        if lead.content_hash and store.content_hash_exists(lead.content_hash):
            lead.is_duplicate = True
            continue

        # Stage 3: semantic dedup
        if vector_store.is_near_duplicate(lead):
            lead.is_duplicate = True
            continue

        # Score
        lead.score = _score_lead(lead)
        if lead.score >= settings.min_lead_score:
            scored.append(lead)

    # Sort by score descending
    scored.sort(key=lambda l: l.score, reverse=True)
    logger.info("score_and_deduplicate: %d qualified leads", len(scored))
    logger.info("__SUMMARY__ %s", json.dumps({"node": "score_and_deduplicate",
        "data": {"evaluated": len(lead_dicts), "qualified": len(scored)}}, ensure_ascii=False))
    return {
        "scored_leads": [lead.model_dump() for lead in scored],
        "messages": [AIMessage(content=f"{len(scored)} leads passed scoring and deduplication.")],
    }


def _score_lead(lead: Lead) -> float:
    score = 0.0
    breakdown: dict[str, float] = {}

    # Contact quality (40 pts max)
    if lead.phone_normalized:
        score += 40; breakdown["phone"] = 40
    elif lead.email:
        score += 30; breakdown["email"] = 30
    elif lead.facebook_url:
        score += 15; breakdown["facebook"] = 15

    # Event specificity (30 pts max)
    import re
    if lead.event_date and re.search(r"\d{4}", lead.event_date):
        score += 30; breakdown["date_specific"] = 30
    elif lead.event_date:
        score += 15; breakdown["date_vague"] = 15

    # Location quality (20 pts max)
    if lead.event_location in _MAJOR_CITIES:
        score += 20; breakdown["location_major"] = 20
    elif lead.event_location:
        score += 10; breakdown["location_other"] = 10

    # Source trust (10 pts max)
    trust = _TRUSTED_PLATFORMS.get(lead.source_platform, 3)
    score += trust; breakdown["source_trust"] = trust

    # LLM confidence multiplier
    score *= max(lead.confidence, 0.5)

    # Recency penalty — handle both naive and aware datetimes
    try:
        now = datetime.now(timezone.utc)
        disc = lead.discovered_at
        if disc.tzinfo is None:
            disc = disc.replace(tzinfo=timezone.utc)
        age_days = (now - disc).days
    except Exception:
        age_days = 0
    if age_days > 90:
        score *= 0.6

    return round(score, 2)


# ────────────────────────────────────────────────────────────────────────
# NODE 7: persist_leads
# ────────────────────────────────────────────────────────────────────────

async def persist_leads(state: AgentState) -> dict[str, Any]:
    """Write scored leads to SQLite + ChromaDB."""
    logger.info("Node: persist_leads")
    store = LeadStore()
    vector_store = VectorStore()

    leads = [Lead(**d) for d in state.get("scored_leads", [])]
    new_count = store.upsert_batch(leads)

    # Add embeddings for newly persisted leads
    new_leads = [l for l in leads if not l.is_duplicate]
    vector_store.add_batch(new_leads)

    total_persisted = state.get("persisted_count", 0) + new_count
    logger.info("persist_leads: +%d new leads (total=%d)", new_count, total_persisted)
    logger.info("__SUMMARY__ %s", json.dumps({"node": "persist_leads",
        "data": {"new": new_count, "total": total_persisted}}, ensure_ascii=False))
    return {
        "persisted_count": total_persisted,
        "messages": [AIMessage(content=f"Persisted {new_count} new leads (total: {total_persisted}).")],
    }


# ────────────────────────────────────────────────────────────────────────
# NODE 8: reflect
# ────────────────────────────────────────────────────────────────────────

async def reflect(state: AgentState) -> dict[str, Any]:
    """Evaluate result quality and decide whether to iterate or finish."""
    logger.info("Node: reflect")
    persisted = state.get("persisted_count", 0)
    target = state.get("target_leads", settings.target_leads_per_run)
    iteration = state.get("iteration", 1)
    max_iter = state.get("max_iterations", settings.max_iterations)

    if persisted >= target or iteration >= max_iter:
        logger.info("__SUMMARY__ %s", json.dumps({"node": "reflect",
            "data": {"continue": False, "persisted": persisted, "target": target, "iteration": iteration, "max_iterations": max_iter}}, ensure_ascii=False))
        return {
            "should_continue": False,
            "reflection_notes": "",
            "messages": [AIMessage(content=f"Done. {persisted}/{target} leads found in {iteration} iterations.")],
        }

    # Ask LLM for feedback on what's missing
    llm = get_llm(
        state.get("llm_provider", "anthropic"),
        state.get("llm_model", "") or settings.claude_model,
        state.get("llm_api_key", ""),
        temperature=0.2,
        max_tokens=500,
    )
    scored_sample = state.get("scored_leads", [])[:5]
    prompt = f"""סבב {iteration}/{max_iter}. נמצאו {persisted}/{target} לידים איכותיים.
דגימת לידים: {json.dumps(scored_sample, ensure_ascii=False, default=str)[:800]}
מה חסר? איזה שאילתות חיפוש נוספות ישפרו את התוצאות? (2-3 משפטים בעברית)"""

    response = await llm.ainvoke([HumanMessage(content=prompt)])
    notes = response.content[:500]
    logger.info("reflect: continuing. Notes: %s", notes[:100])
    logger.info("__SUMMARY__ %s", json.dumps({"node": "reflect",
        "data": {"continue": True, "persisted": persisted, "target": target,
                 "iteration": iteration, "max_iterations": max_iter, "notes": notes[:120]}}, ensure_ascii=False))

    return {
        "should_continue": True,
        "reflection_notes": notes,
        "messages": [AIMessage(content=f"Reflection (iter {iteration}): {notes}")],
    }
