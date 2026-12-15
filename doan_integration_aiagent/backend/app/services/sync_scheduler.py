"""Sync Scheduler - Schedule automatic product syncs"""
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Any, Dict, Optional
from datetime import datetime, timezone
import logging

from app.models import Organization
from app.models.system_log import SystemLog, LogLevel, LogType
from app.services.product_sync_mapping_validation import validate_mapping_readiness
from app.services.product_sync_queue import enqueue_product_sync_job
from app.services.notification_service import sync_notification_manager
from app.db.database import AsyncSessionLocal

logger = logging.getLogger(__name__)

# Maximum consecutive failures before marking org as sync_failed
_MAX_CONSECUTIVE_FAILURES = 3
# Redis lock TTL for preventing concurrent syncs (seconds)
_SYNC_LOCK_TTL = 600  # 10 minutes


class SyncScheduler:
    """Manage scheduled product syncs"""

    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.is_running = False

    def start(self):
        """Start the scheduler"""
        if not self.is_running:
            self.scheduler.start()
            self.is_running = True
            logger.info("Sync scheduler started")
            setup_global_jobs(self.scheduler)

    def shutdown(self):
        """Shutdown the scheduler"""
        if self.is_running:
            self.scheduler.shutdown(wait=False)
            self.is_running = False
            logger.info("Sync scheduler shut down")

    def add_sync_job(
        self,
        organization_id: str,
        schedule_type: str = "interval",
        **schedule_params,
    ):
        """
        Add a sync job for an organization.

        Args:
            organization_id: Organization UUID string
            schedule_type: "interval" or "cron"
            schedule_params:
                - For interval: hours=1, minutes=30
                - For cron: hour=2, minute=0, day_of_week="mon,wed,fri"
        """
        job_id = f"sync_{organization_id}"

        if self.scheduler.get_job(job_id):
            self.scheduler.remove_job(job_id)

        if schedule_type == "interval":
            trigger = IntervalTrigger(**schedule_params)
        elif schedule_type == "cron":
            trigger = CronTrigger(**schedule_params)
        else:
            raise ValueError(f"Unknown schedule type: {schedule_type}")

        self.scheduler.add_job(
            self._run_sync,
            trigger=trigger,
            id=job_id,
            args=[organization_id],
            replace_existing=True,
        )

        logger.info(f"Added sync job for organization {organization_id} ({schedule_type}: {schedule_params})")

    def remove_sync_job(self, organization_id: str):
        """Remove sync job for an organization"""
        job_id = f"sync_{organization_id}"
        if self.scheduler.get_job(job_id):
            self.scheduler.remove_job(job_id)
            logger.info(f"Removed sync job for organization {organization_id}")

    def reload_job_for_org(self, organization_id: str, config: Dict[str, Any]):
        """
        Hot-reload the scheduled job for an org when its config changes.
        If schedule.enabled is False (or absent), the existing job is removed.
        """
        schedule = config.get("schedule") if config else None

        if not schedule or not schedule.get("enabled"):
            self.remove_sync_job(organization_id)
            logger.info(f"Sync schedule disabled for org {organization_id}")
            return

        try:
            self.add_sync_job(
                organization_id=organization_id,
                schedule_type=schedule.get("type", "interval"),
                **schedule.get("params", {"hours": 1}),
            )
        except Exception as exc:
            logger.error(f"Failed to reload sync job for org {organization_id}: {exc}")

    async def _run_sync(self, organization_id: str):
        """Execute sync for an organization with Redis lock, retry, and sync_failed tracking."""
        from uuid import UUID
        from app.core.redis import get_redis

        org_uuid = UUID(organization_id)
        lock_key = f"sync_lock:{organization_id}"
        redis = await get_redis()

        # --- Acquire Redis lock (prevent concurrent syncs for same org) ---
        acquired = await redis.set(lock_key, "1", ex=_SYNC_LOCK_TTL, nx=True)
        if not acquired:
            logger.info(f"Sync already running for org {organization_id} — skipping (lock held)")
            return

        logger.info(f"Enqueueing scheduled product sync for organization {organization_id}")

        try:
            # Check if org is in sync_failed state — skip until manually reset
            async with AsyncSessionLocal() as check_db:
                res = await check_db.execute(select(Organization).where(Organization.id == org_uuid))
                org = res.scalar_one_or_none()
                if org:
                    cfg = org.product_sync_config or {}
                    if cfg.get("sync_failed"):
                        logger.warning(
                            f"Org {organization_id} is in sync_failed state — skipping scheduled sync. "
                            "Reset via POST /product-sync/reset-failure"
                        )
                        return

            async with AsyncSessionLocal() as db:
                res = await db.execute(select(Organization).where(Organization.id == org_uuid))
                org = res.scalar_one_or_none()
                if not org:
                    logger.warning("Scheduled sync: org %s not found", organization_id)
                    return
                cfg = dict(org.product_sync_config or {})
                ready, missing, _warnings = validate_mapping_readiness(cfg)
                if not ready:
                    logger.warning(
                        "Scheduled sync skipped for org %s — mapping not ready: %s",
                        organization_id,
                        missing,
                    )
                    return

            try:
                await enqueue_product_sync_job(
                    organization_id,
                    dry_run=False,
                    triggered_by="scheduled",
                )
                logger.info("Enqueued scheduled product sync job for org %s", organization_id)
            except Exception as exc:
                logger.exception("Failed to enqueue scheduled sync for org %s", organization_id)
                async with AsyncSessionLocal() as db:
                    await _persist_sync_result(
                        db,
                        org_uuid,
                        {"created": 0, "updated": 0, "errors": 1},
                        LogLevel.ERROR,
                        triggered_by="scheduled",
                        error_detail=str(exc),
                        increment_failures=True,
                        max_failures=_MAX_CONSECUTIVE_FAILURES,
                    )

        finally:
            await redis.delete(lock_key)


async def _persist_sync_result(
    db: AsyncSession,
    organization_id: Any,
    stats: Dict[str, int],
    level: LogLevel,
    triggered_by: str = "scheduled",
    error_detail: Optional[str] = None,
    consecutive_failures: Optional[int] = None,
    increment_failures: bool = False,
    max_failures: int = _MAX_CONSECUTIVE_FAILURES,
):
    """
    Write a SystemLog row and update org.product_sync_config with last sync metadata.

    Args:
        consecutive_failures: If provided, overwrite the consecutive_failures counter (e.g. 0 on success).
        increment_failures: If True, increment the existing counter and mark sync_failed when max reached.
        max_failures: Threshold before marking sync_failed.
    """
    now = datetime.now(timezone.utc)
    created = stats.get("created", 0)
    updated = stats.get("updated", 0)
    errors = stats.get("errors", 0)

    if level == LogLevel.ERROR:
        message = f"Đồng bộ lỗi: {errors} lỗi. {error_detail or ''}"
    else:
        message = f"Đồng bộ thành công: {created} tạo mới, {updated} cập nhật, {errors} lỗi."

    log_entry = SystemLog(
        organization_id=organization_id,
        log_type=LogType.PRODUCT_SYNC,
        level=level.value,
        message=message,
        extra_data={
            "created": created,
            "updated": updated,
            "errors": errors,
            "triggered_by": triggered_by,
        },
    )
    db.add(log_entry)

    # Update last_sync_* fields inside org.product_sync_config
    result = await db.execute(
        select(Organization).where(Organization.id == organization_id)
    )
    org = result.scalar_one_or_none()
    if org:
        existing_config = dict(org.product_sync_config or {})
        existing_config["last_sync_at"] = now.isoformat()
        existing_config["last_sync_status"] = level.value
        existing_config["last_sync_result"] = {
            "created": created,
            "updated": updated,
            "errors": errors,
            "triggered_by": triggered_by,
        }

        # Handle consecutive failure tracking
        if consecutive_failures is not None:
            existing_config["consecutive_failures"] = consecutive_failures
            if consecutive_failures == 0:
                existing_config.pop("sync_failed", None)
        elif increment_failures:
            current = existing_config.get("consecutive_failures", 0) + 1
            existing_config["consecutive_failures"] = current
            if current >= max_failures:
                existing_config["sync_failed"] = True
                logger.error(
                    f"Org {organization_id} marked sync_failed after {current} consecutive failures"
                )
                # Notify WebSocket clients
                import asyncio as _asyncio
                _asyncio.create_task(
                    sync_notification_manager.notify_sync_failed(
                        org_id=str(organization_id),
                        error=error_detail or "",
                        consecutive=current,
                    )
                )
                # Fire-and-forget alert notification
                alert_url = existing_config.get("alert_webhook_url")
                if alert_url:
                    _asyncio.create_task(
                        _send_alert_notification(
                            webhook_url=alert_url,
                            organization_id=str(organization_id),
                            consecutive_failures=current,
                        )
                    )

        org.product_sync_config = existing_config

    await db.commit()


async def _send_alert_notification(
    webhook_url: str,
    organization_id: str,
    consecutive_failures: int,
) -> None:
    """Send an alert notification (e.g. to n8n) when an org enters sync_failed state."""
    import httpx
    payload = {
        "event": "sync_failed",
        "organization_id": organization_id,
        "consecutive_failures": consecutive_failures,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "message": (
            f"Product sync for org {organization_id} has failed {consecutive_failures} "
            "times in a row and has been paused. Reset via POST /api/v1/product-sync/reset-failure."
        ),
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.post(webhook_url, json=payload)
        logger.info(f"Alert sent to {webhook_url} for org {organization_id}")
    except Exception as exc:
        logger.warning(f"Failed to send alert to {webhook_url}: {exc}")


# Singleton instance
sync_scheduler = SyncScheduler()


def setup_global_jobs(scheduler: AsyncIOScheduler) -> None:
    """Register global (non-org-specific) background jobs."""
    from app.services.catalog_vector_index import refresh_catalog_indexes

    scheduler.add_job(
        refresh_catalog_indexes,
        trigger=IntervalTrigger(minutes=2),
        id="global_catalog_vectors",
        max_instances=1,
        coalesce=True,
        replace_existing=True,
    )
    # Legal ingestion: daily at 02:00 AM
    scheduler.add_job(
        _run_legal_ingestion_job,
        trigger=CronTrigger(hour=2, minute=0),
        id="global_legal_ingestion",
        replace_existing=True,
    )
    # Anomaly detection: every 6 hours
    scheduler.add_job(
        _run_anomaly_detection_job,
        trigger=CronTrigger(hour="*/6", minute=0),
        id="global_anomaly_detection",
        replace_existing=True,
    )
    # Tax calendar reminder: daily at 08:00 AM
    scheduler.add_job(
        _run_tax_reminder_job,
        trigger=CronTrigger(hour=8, minute=0),
        id="global_tax_reminder",
        replace_existing=True,
    )
    # FAQ suggestions: every Monday at 03:00 AM
    scheduler.add_job(
        _run_faq_generation_job,
        trigger=CronTrigger(day_of_week="mon", hour=3, minute=0),
        id="global_faq_generation",
        replace_existing=True,
    )
    logger.info(
        "Global jobs registered: legal_ingestion (daily 02:00), "
        "anomaly_detection (every 6h), tax_reminder (daily 08:00), "
        "faq_generation (weekly Mon 03:00)"
    )


async def _run_legal_ingestion_job() -> None:
    """Wrapper called by APScheduler for legal ingestion."""
    try:
        from app.services.legal_ingestion import legal_ingestion_job
        await legal_ingestion_job()
    except Exception as exc:
        logger.error("Legal ingestion job failed: %s", exc)


async def _run_anomaly_detection_job() -> None:
    """Wrapper called by APScheduler for anomaly detection."""
    try:
        from app.services.anomaly_service import run_anomaly_checks_all_orgs
        await run_anomaly_checks_all_orgs()
    except Exception as exc:
        logger.error("Anomaly detection job failed: %s", exc)


async def _run_tax_reminder_job() -> None:
    """Daily 08:00 AM: push tax deadline reminders (7 days and 1 day ahead)."""
    from datetime import date, timedelta
    from sqlalchemy import select
    from app.models.tax_event import TaxEvent
    from app.models.organization import Organization
    from app.services.notification_service import connection_manager

    today = date.today()
    reminder_days = [7, 1]

    try:
        async with AsyncSessionLocal() as db:
            orgs_result = await db.execute(select(Organization))
            orgs = list(orgs_result.scalars().all())

        for org in orgs:
            try:
                async with AsyncSessionLocal() as db:
                    for days in reminder_days:
                        target = today + timedelta(days=days)
                        result = await db.execute(
                            select(TaxEvent).where(
                                TaxEvent.organization_id == org.id,
                                TaxEvent.due_date == target,
                                TaxEvent.is_completed == False,
                            )
                        )
                        events = result.scalars().all()
                        for event in events:
                            payload = {
                                "type": "tax_reminder",
                                "days_until": days,
                                "event_id": str(event.id),
                                "title": event.title,
                                "due_date": event.due_date.isoformat(),
                                "message": (
                                    f"⏰ Nhắc nhở: '{event.title}' đến hạn "
                                    f"{'ngày mai' if days == 1 else f'sau {days} ngày'} "
                                    f"({event.due_date.strftime('%d/%m/%Y')})."
                                ),
                            }
                            await connection_manager.broadcast_to_organization(str(org.id), payload)
                            logger.info(
                                "Tax reminder sent for org %s: %s (due in %dd)",
                                org.id, event.title, days
                            )
            except Exception as exc:
                logger.warning("Tax reminder failed for org %s: %s", org.id, exc)
    except Exception as exc:
        logger.error("Tax reminder job failed: %s", exc)


async def _run_faq_generation_job() -> None:
    """Weekly Monday 03:00 AM: regenerate FAQ suggestions for all orgs."""
    try:
        async with AsyncSessionLocal() as db:
            from app.models.organization import Organization
            result = await db.execute(select(Organization))
            orgs = list(result.scalars().all())

        for org in orgs:
            try:
                async with AsyncSessionLocal() as db:
                    from app.services.faq_generator import generate_faq_suggestions
                    suggestions = await generate_faq_suggestions(db, org.id)
                    logger.info(
                        "FAQ generation: %d suggestions for org %s",
                        len(suggestions),
                        org.id,
                    )
            except Exception as exc:
                logger.warning("FAQ generation failed for org %s: %s", org.id, exc)
    except Exception as exc:
        logger.error("FAQ generation job failed: %s", exc)


async def setup_scheduled_syncs():
    """Setup scheduled syncs for all organizations on startup."""
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Organization))
        organizations = result.scalars().all()

        configured = 0
        for org in organizations:
            config = org.product_sync_config or {}
            schedule = config.get("schedule")

            if not schedule or not schedule.get("enabled"):
                continue

            try:
                sync_scheduler.add_sync_job(
                    organization_id=str(org.id),
                    schedule_type=schedule.get("type", "interval"),
                    **schedule.get("params", {"hours": 1}),
                )
                configured += 1
                logger.info(f"Configured scheduled sync for {org.name}")
            except Exception as exc:
                logger.error(f"Failed to schedule sync for {org.name}: {exc}")

        logger.info(f"setup_scheduled_syncs: {configured} org(s) scheduled")
