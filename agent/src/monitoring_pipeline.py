from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import UTC, datetime

from src.connectors.base import BaseConnector
from src.models import MonitorEvent
from src.monitors.access_monitor import AccessMonitor
from src.monitors.alert_pipeline import AlertPipeline
from src.monitors.anomaly_detector import Anomaly, calculate_risk_score
from src.monitors.query_monitor import QueryMonitor

_SELECT_RE = re.compile(r"\bselect\s+(.*?)\s+from\s+([\w.\"]+)", re.IGNORECASE | re.DOTALL)
_CONTROL_MAP = {
    "mass_select": ["ECC 2-2-3", "PDPL art-14"],
    "frequency": ["ECC 2-6-1", "PDPL art-19"],
    "wildcard_select": ["ECC 2-2-3", "PDPL art-14"],
    "new_column": ["PDPL art-14", "PDPL art-19"],
    "new_accessor": ["ECC 2-2-1", "PDPL art-14"],
    "off_hours": ["ECC 2-6-1", "PDPL art-19"],
    "privilege_escalation": ["ECC 2-2-3", "PDPL art-19"],
}


@dataclass
class MonitorCycle:
    events: list[MonitorEvent]
    metrics: dict


class ContinuousMonitor:
    def __init__(self, agent_id: str):
        self._agent_id = agent_id
        self._initialized = False
        self._query_counters: dict[str, tuple[int, int]] = {}
        self._accessors: set[str] = set()
        self._role_state: dict[str, tuple[bool, bool, bool, bool]] = {}
        self._columns: dict[str, set[str]] = {}
        self._alerts = AlertPipeline(agent_id=agent_id)

    async def collect(self, connector: BaseConnector) -> MonitorCycle:
        query_monitor = QueryMonitor()
        queries = await query_monitor.collect(connector)
        connections = await AccessMonitor().collect(connector)
        roles = await self._collect_roles(connector)
        anomalies = [] if not self._initialized else self._analyze(queries, connections, roles)
        self._update_baseline(queries, connections, roles)
        self._initialized = True

        events = []
        for anomaly in anomalies:
            if self._alerts.is_duplicate(anomaly):
                continue
            self._alerts.record_seen(anomaly)
            event = self._alerts.build_event(anomaly, calculate_risk_score(anomaly))
            event.related_controls = _CONTROL_MAP.get(anomaly.type, [])
            event.recommended_action = self._recommendation(anomaly.type)
            events.append(event)

        return MonitorCycle(
            events=events,
            metrics={
                "database_reachable": True,
                "tracked_queries": len(queries),
                "active_connections": len(connections),
                "query_monitor_available": query_monitor.available,
                "baseline_ready": self._initialized,
                "anomalies_detected": len(anomalies),
                "events_sent": len(events),
                "rules_enabled": len(_CONTROL_MAP),
            },
        )

    async def _collect_roles(self, connector: BaseConnector) -> list[dict]:
        try:
            return await connector.execute_query(
                "SELECT rolname, rolsuper, rolcreaterole, rolcreatedb, rolbypassrls "
                "FROM pg_roles WHERE rolcanlogin"
            )
        except Exception:
            return []

    def _analyze(
        self, queries: list[dict], connections: list[dict], roles: list[dict]
    ) -> list[Anomaly]:
        anomalies = []
        for row in queries:
            query = str(row.get("query") or "")
            fingerprint = hashlib.sha256(query.encode()).hexdigest()[:16]
            calls = int(row.get("calls") or 0)
            rows = int(row.get("rows") or 0)
            previous_calls, previous_rows = self._query_counters.get(fingerprint, (calls, rows))
            delta_calls = max(calls - previous_calls, 0)
            delta_rows = max(rows - previous_rows, 0)
            user = str(row.get("user_name") or row.get("userid") or "unknown")
            match = _SELECT_RE.search(query)
            table = match.group(2).strip('"') if match else "unknown"
            nca_level = 3
            if delta_rows >= 10_000:
                anomalies.append(
                    Anomaly(
                        "mass_select",
                        nca_level,
                        delta_rows / 10_000,
                        detail=f"fingerprint={fingerprint}; rows={delta_rows}",
                    )
                )
            if delta_calls >= 500:
                anomalies.append(
                    Anomaly(
                        "frequency",
                        nca_level,
                        delta_calls / 500,
                        detail=f"fingerprint={fingerprint}; calls={delta_calls}",
                    )
                )
            if match and "*" in match.group(1):
                anomalies.append(
                    Anomaly(
                        "wildcard_select",
                        nca_level,
                        detail=f"fingerprint={fingerprint}; table={table}",
                    )
                )
            if match and "*" not in match.group(1):
                columns = {
                    part.strip().split()[-1].strip('"') for part in match.group(1).split(",")
                }
                key = f"{user}:{table}"
                previous = self._columns.get(key)
                new_columns = columns - previous if previous is not None else set()
                if new_columns:
                    anomalies.append(
                        Anomaly(
                            "new_column",
                            nca_level,
                            detail=f"table={table}; new_columns={len(new_columns)}",
                        )
                    )

        current_hour = datetime.now(UTC).hour
        for row in connections:
            key = self._access_key(row)
            if key not in self._accessors:
                anomalies.append(Anomaly("new_accessor", 3, is_new_user=True, detail=key))
                if current_hour < 5 or current_hour >= 22:
                    anomalies.append(
                        Anomaly("off_hours", 3, detail=f"accessor={key}; hour_utc={current_hour}")
                    )

        for row in roles:
            name = str(row.get("rolname") or "")
            state = self._role_tuple(row)
            previous = self._role_state.get(name)
            if previous is not None and any(
                current and not old for current, old in zip(state, previous, strict=True)
            ):
                anomalies.append(
                    Anomaly("privilege_escalation", 4, deviation=100, detail=f"role={name}")
                )
        return anomalies

    def _update_baseline(
        self, queries: list[dict], connections: list[dict], roles: list[dict]
    ) -> None:
        for row in queries:
            query = str(row.get("query") or "")
            fingerprint = hashlib.sha256(query.encode()).hexdigest()[:16]
            self._query_counters[fingerprint] = (
                int(row.get("calls") or 0),
                int(row.get("rows") or 0),
            )
            match = _SELECT_RE.search(query)
            if match and "*" not in match.group(1):
                user = str(row.get("user_name") or row.get("userid") or "unknown")
                table = match.group(2).strip('"')
                columns = {
                    part.strip().split()[-1].strip('"') for part in match.group(1).split(",")
                }
                self._columns.setdefault(f"{user}:{table}", set()).update(columns)
        self._accessors.update(self._access_key(row) for row in connections)
        self._role_state = {str(row.get("rolname") or ""): self._role_tuple(row) for row in roles}

    def _access_key(self, row: dict) -> str:
        user = str(row.get("usename") or "unknown")
        address = str(row.get("client_addr") or "local")
        application = str(row.get("application_name") or "unknown")
        return f"{user}@{address}:{application}"

    def _role_tuple(self, row: dict) -> tuple[bool, bool, bool, bool]:
        return tuple(
            bool(row.get(name))
            for name in ("rolsuper", "rolcreaterole", "rolcreatedb", "rolbypassrls")
        )

    def _recommendation(self, anomaly_type: str) -> str:
        return {
            "mass_select": "Validate the bulk read and temporarily restrict the account if unauthorized",
            "frequency": "Review query volume and application rate limits",
            "wildcard_select": "Use explicit columns and verify least-privilege access",
            "new_column": "Confirm the newly accessed personal-data fields are authorized",
            "new_accessor": "Verify the new database accessor and source address",
            "off_hours": "Confirm the off-hours access with the account owner",
            "privilege_escalation": "Immediately verify and revoke unauthorized role elevation",
        }.get(anomaly_type, "Review and investigate")
