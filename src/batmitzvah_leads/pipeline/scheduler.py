"""APScheduler-based cron runner for automated recurring lead searches."""

import asyncio
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from batmitzvah_leads.config import settings
from batmitzvah_leads.memory.lead_store import LeadStore

logger = logging.getLogger(__name__)


async def _run_daily_search():
    """Daily scheduled run: find 50 leads Israel-wide."""
    from batmitzvah_leads.pipeline.runner import LeadFinderPipeline
    pipeline = LeadFinderPipeline(
        target_leads=settings.target_leads_per_run,
        max_iterations=settings.max_iterations,
    )
    result = await pipeline.run()
    run_id = result["run_id"]

    # Auto-export CSV
    path = f"data/leads_{run_id[:8]}.csv"
    pipeline.export_csv(path, min_score=settings.min_lead_score)
    logger.info("Scheduled run complete. CSV: %s", path)


async def _cleanup_old_leads():
    """Weekly cleanup: delete leads older than retention_days."""
    store = LeadStore()
    deleted = store.delete_old_leads()
    logger.info("Cleanup: deleted %d old leads", deleted)


def start_scheduler():
    """Start the APScheduler with daily search + weekly cleanup jobs."""
    scheduler = AsyncIOScheduler()

    # Daily search at 06:00 Israel time
    scheduler.add_job(
        _run_daily_search,
        CronTrigger(hour=6, minute=0, timezone="Asia/Jerusalem"),
        id="daily_search",
        name="Daily bat mitzvah lead search",
        replace_existing=True,
    )

    # Weekly cleanup on Sunday at 03:00
    scheduler.add_job(
        _cleanup_old_leads,
        CronTrigger(day_of_week="sun", hour=3, minute=0, timezone="Asia/Jerusalem"),
        id="weekly_cleanup",
        name="Weekly old lead cleanup",
        replace_existing=True,
    )

    scheduler.start()
    logger.info("Scheduler started: daily search at 06:00, weekly cleanup on Sunday 03:00.")

    try:
        asyncio.get_event_loop().run_forever()
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
        logger.info("Scheduler stopped.")


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)
    start_scheduler()
