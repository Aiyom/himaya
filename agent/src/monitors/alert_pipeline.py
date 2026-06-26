from __future__ import annotations

from datetime import UTC, datetime

from src.models import MonitorEvent
from src.monitors.anomaly_detector import Anomaly


class AlertPipeline:
    def __init__(self, agent_id: str = "", dedup_window_minutes: int = 15):
        self._agent_id = agent_id
        self._dedup_window = dedup_window_minutes * 60
        self._seen: dict[str, float] = {}

    def score_to_severity(self, score: int) -> str:
        if score >= 81:
            return "critical"
        if score >= 61:
            return "high"
        if score >= 31:
            return "warning"
        return "info"

    def _anomaly_key(self, anomaly: Anomaly) -> str:
        return f"{anomaly.type}:{anomaly.nca_level}"

    def is_duplicate(self, anomaly: Anomaly) -> bool:
        last_seen = self._seen.get(self._anomaly_key(anomaly))
        if last_seen is None:
            return False
        return (datetime.now(UTC).timestamp() - last_seen) < self._dedup_window

    def record_seen(self, anomaly: Anomaly) -> None:
        self._seen[self._anomaly_key(anomaly)] = datetime.now(UTC).timestamp()

    def build_event(self, anomaly: Anomaly, risk_score: int) -> MonitorEvent:
        return MonitorEvent(
            agent_id=self._agent_id,
            timestamp=datetime.now(UTC).isoformat(),
            event_type=anomaly.type,
            severity=self.score_to_severity(risk_score),
            risk_score=risk_score,
            details={"detail": anomaly.detail, "nca_level": anomaly.nca_level},
            related_controls=[],
            recommended_action="Review and investigate",
        )
