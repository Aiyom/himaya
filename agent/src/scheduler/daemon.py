from __future__ import annotations

from collections.abc import Awaitable, Callable

import structlog

try:
    from apscheduler.schedulers.asyncio import AsyncIOScheduler
    from apscheduler.triggers.cron import CronTrigger
    from apscheduler.triggers.interval import IntervalTrigger
except ImportError:
    AsyncIOScheduler = None
    CronTrigger = None
    IntervalTrigger = None

logger = structlog.get_logger()


class AgentDaemon:
    def __init__(
        self,
        scan_schedule: str,
        monitor_interval: int,
        scan_callback: Callable[[], Awaitable[None]],
        monitor_callback: Callable[[], Awaitable[None]],
    ):
        self._scan_schedule = scan_schedule
        self._monitor_interval = monitor_interval
        self._scan_callback = scan_callback
        self._monitor_callback = monitor_callback
        self._scheduler = AsyncIOScheduler() if AsyncIOScheduler else None

    def _parse_cron(self, cron_expr: str) -> dict[str, str]:
        parts = cron_expr.strip().split()
        keys = ["minute", "hour", "day", "month", "day_of_week"]
        return dict(zip(keys, parts, strict=False))

    def setup(self) -> None:
        if self._scheduler is None or CronTrigger is None or IntervalTrigger is None:
            raise RuntimeError("apscheduler is not installed")
        cron_parts = self._parse_cron(self._scan_schedule)
        self._scheduler.add_job(
            self._scan_callback,
            trigger=CronTrigger(**cron_parts),
            id="full_security_scan",
            name="Full Security and Compliance Scan",
            coalesce=True,
            max_instances=1,
        )
        self._scheduler.add_job(
            self._monitor_callback,
            trigger=IntervalTrigger(seconds=self._monitor_interval),
            id="continuous_monitor",
            name="Continuous Monitor",
            coalesce=True,
            max_instances=1,
        )
        logger.info("daemon_setup", scan_schedule=self._scan_schedule, monitor_interval=self._monitor_interval)

    def start(self) -> None:
        if self._scheduler is None:
            raise RuntimeError("apscheduler is not installed")
        self._scheduler.start()
        logger.info("daemon_started")

    def stop(self) -> None:
        if self._scheduler is not None:
            self._scheduler.shutdown(wait=False)
            logger.info("daemon_stopped")
